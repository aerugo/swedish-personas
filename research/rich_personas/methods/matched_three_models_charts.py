"""Standalone Matplotlib charts for the matched model experiment."""
import os
os.environ.setdefault('MPLCONFIGDIR','/private/tmp/swedish-personas-mpl')
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
R=Path(__file__).resolve().parents[3]/'artifacts/rich/matched_three_models10_20261130'
d=json.loads((R/'metrics.json').read_text());rs=d['records'];arms=['gemma','nemotron','kimi']
colors={'gemma':'#297d74','nemotron':'#b26c25','kimi':'#6954a3'}
labels={s['arm']:s['label'] for s in d['summary']}
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none','savefig.facecolor':'#fbfaf6','axes.facecolor':'#fbfaf6','figure.facecolor':'#fbfaf6'})
chart=R/'charts';chart.mkdir(exist_ok=True)
names=[f"{r['person_index']:02d}  {r['name']} ({r['age']})" for r in rs if r['arm']=='gemma']
fig,axs=plt.subplots(1,3,figsize=(17,10.5),sharey=True)
y=np.arange(10)
for ax,metric,title,scale in zip(axs,['active_wall_seconds','prompt_tokens','completion_tokens'],['Aktiv genereringstid (sekunder)','Indatatoken (tusental)','Utdatatoken (tusental)'],[1,1000,1000]):
    for j,key in enumerate(arms):
        data=[r for r in rs if r['arm']==key]
        vals=[r[metric]/scale if r[metric] is not None else r['known_token_subtotals'][metric]/scale for r in data]
        bars=ax.barh(y+(j-1)*.24,vals,height=.20,color=colors[key],label=labels[key])
        for b,v,r in zip(bars,vals,data):
            missing=metric!='active_wall_seconds' and not r['tokens_complete']
            if missing:b.set_hatch('///')
            if np.isfinite(v):ax.text(v,b.get_y()+b.get_height()/2,' '+('≥' if missing else '')+(f'{v:.0f}' if scale==1 else f'{v:.1f}'),va='center',fontsize=8,color='#34413e')
    ax.set_title(title,pad=16,fontsize=12,fontweight='bold');ax.set_axisbelow(True);ax.grid(axis='x',alpha=.16)
    ax.margins(x=.18);ax.set_yticks(y,labels=names);ax.tick_params(axis='y',length=0)
axs[0].invert_yaxis();fig.suptitle('Samma tio statistiska personer · tre modellversioner',fontsize=19,x=.39,y=.98)
fig.legend(*axs[0].get_legend_handles_labels(),loc='upper center',bbox_to_anchor=(.56,.946),ncol=3,frameon=False)
fig.text(.03,.025,'Hela genereringskedjan och alla försök ingår. Aktiv tid utesluter väntan mellan återhämtningsfaser.\nStreckade tokenstaplar är undre gränser vid saknat serverkvitto. Tokenisering, resonemangsläge och last skiljer sig.',fontsize=10,color='#53615d')
fig.subplots_adjust(left=.23,right=.97,top=.88,bottom=.10,wspace=.17)
fig.savefig(chart/'per_person_comparison.svg');fig.savefig(chart/'per_person_comparison.png',dpi=180);plt.close(fig)
# Stages show why the record-level cost differs, including schema failures.
fig,ax=plt.subplots(figsize=(11,4.7));bottom=np.zeros(3)
stages=['temperament','work','life','prose'];palette=['#b8c5c0','#7e9f96','#41786e','#243e3a']
for stage,color in zip(stages,palette):
    vals=[sum(c['elapsed_seconds'] for c in d['calls'] if c['arm']==a and c['stage']==stage)/10 for a in arms]
    ax.bar(arms,vals,bottom=bottom,color=color,label={'temperament':'Temperament','work':'Arbetsprofil','life':'Livsunderlag','prose':'Sluttexter'}[stage],width=.55)
    bottom+=np.array(vals)
ax.set_xticks(range(3),[labels[a] for a in arms]);ax.set_ylabel('Sekunder per statistisk person, medelvärde')
ax.set_title('Kvitterad inferenstid per steg (serverfel utan kvitto saknas)',fontsize=16,pad=20)
ax.legend(ncol=4,loc='upper center',bbox_to_anchor=(.5,-.13),frameon=False);ax.grid(axis='y',alpha=.16);ax.set_axisbelow(True)
for i,t in enumerate(bottom):ax.text(i,t,f'{t:.1f} s',ha='center',va='bottom')
fig.tight_layout();fig.subplots_adjust(bottom=.22)
fig.savefig(chart/'stage_time.svg');fig.savefig(chart/'stage_time.png',dpi=180);plt.close(fig)
print('Saved 2 SVG charts and 2 PNG exports.')
