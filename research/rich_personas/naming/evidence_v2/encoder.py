"""Trainable byte CNN: every Unicode spelling has an embedding, no OOV token.

Long inputs are chunked and averaged; originals are preserved by the inventory.
Chunk pooling is a representation choice, not a promise of lossless embedding.
"""
import torch
from torch import nn
from torch.nn import functional as F

class ByteEncoder(nn.Module):
    def __init__(self,classes,dimension=64):
        super().__init__()
        self.embedding=nn.Embedding(259,32,padding_idx=0)
        self.convs=nn.ModuleList(nn.Conv1d(32,32,k,padding=k//2) for k in (3,5,7))
        self.project=nn.Linear(96,dimension)
        self.head=nn.Linear(dimension,classes)
    def forward(self,tokens):
        x=self.embedding(tokens).transpose(1,2)
        mask=tokens.ne(0).unsqueeze(1)
        pools=[F.gelu(c(x)).masked_fill(~mask,-1e4).amax(dim=2) for c in self.convs]
        e=F.normalize(self.project(torch.cat(pools,dim=1)),dim=-1)
        return e,self.head(e)


def tokenize(texts,device='cpu',chunk_size=160):
    chunks=[];owners=[]
    for i,text in enumerate(texts):
        data=list(text.encode('utf-8',errors='surrogatepass'))
        for start in range(0,max(1,len(data)),chunk_size):
            chunks.append([257]+[b+1 for b in data[start:start+chunk_size]]+[258]);owners.append(i)
    width=max(map(len,chunks));t=torch.zeros(len(chunks),width,dtype=torch.long,device=device)
    for i,c in enumerate(chunks):t[i,:len(c)]=torch.tensor(c,device=device)
    return t,owners


def encode(model,texts,device='cpu'):
    tokens,owners=tokenize(texts,device)
    e,logits=model(tokens)
    if len(owners)==len(texts):return e,logits
    indices=torch.tensor(owners,device=device)
    output=torch.zeros(len(texts),e.shape[1],device=device).index_add_(0,indices,e)
    output=F.normalize(output,dim=-1)
    return output,model.head(output)


def multitask_loss(model,texts,targets,device,variant_pairs=(),observed_pairs=()):
    embeddings,logits=encode(model,texts,device)
    loss=-(targets*F.log_softmax(logits,dim=-1)).sum(-1).mean()
    terms={'association':float(loss.detach()),'variant':None,'pair':None}
    for name,pairs,weight in [('variant',variant_pairs,.25),('pair',observed_pairs,.1)]:
        if not pairs:continue
        a,_=encode(model,[p[0] for p in pairs],device);b,_=encode(model,[p[1] for p in pairs],device)
        term=(1-(a*b).sum(-1)).mean();loss=loss+weight*term;terms[name]=float(term.detach())
    return loss,terms
