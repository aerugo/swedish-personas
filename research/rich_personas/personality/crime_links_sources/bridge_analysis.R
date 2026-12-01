source('XXX/00 MA_functions.R') ##replace XXX by your working directory
options(width = 500)
options(max.print = 20000)

########## HEX - Big5 intercorrelations

f <- 'XXX/data_ma_big5-hexaco.csv' ##replace XXX by your working directory
rd <- read.csv(f, stringsAsFactors = F)

# pick correct cor class
dt <- subset(rd, subset = (rd$CorrClass ==  'int'))

#head(dt)


########### do MA

hex <- c("hex hh","hex em","hex ex","hex ag","hex co","hex op")
big5 <- c("big5 ex","big5 ag","big5 co","big5 ne","big5 op")

# store resutls
res <- matrix(NA, nrow = 1, ncol=31)
colnames(res) <- c('pred','cat','crit','k','n',
                   'estm','se','p','I2','I2l','I2u','Q','pQ','tau2',
                   'cEstm','cSE','cP','cI2','cI2l','cI2u','cQ','cPQ','ctau2',
                   'beggTau', 'beggP', 'eggerZ', 'eggerP', 'tfK','tfKp','tfaEstm','tfaEstmP')
res <- data.frame(res)
plots <- list()

cnt <- 0
for(h in 1:length(hex)){
  for(c in 1:length(big5)){

      cnt <- cnt + 1 
      print(paste(hex[h], big5[c]))
      
      # get data
      subset <- ( ((dt$Predictor==hex[h] & dt$Criterion == big5[c]) | (dt$Predictor==big5[c] & dt$Criterion == hex[h]) ) & 
                   (is.na(dt$Aggregated) | dt$Aggregated == 1))
      cdata <- subset(dt, subset)
      
      
      # do MA
      cMA <- doActualMA(cdata, hex[h], big5[c])
      res[cnt, ] <- cMA[[1]]
      plots[[cnt]] <- cMA[[2]]
      
  }
}



########### show results

# bare bones results
res[,1:13]

# corrected estm results
res[,c(1:5,14:21)]

# publication bias
res[,c(1:5,22:28)]



#######################################################

########## moderator analyses


#### versions

## hex
table(dt$HEXversion, useNA = 'a')
mHexVersion.60 <- mHexVersion.200 <- mHexVersion.100 <- rep(0, nrow(dt))
mHexVersion.60[dt$HEXversion == 'hex-60'] <- 1 
mHexVersion.100[dt$HEXversion == 'hex-100'] <- 1 
mHexVersion.200[dt$HEXversion == 'hex-200'] <- 1 
# use effect coding
mHexVersion.60[!dt$HEXversion %in% c('hex-60','hex-100','hex-200')] <- -1
mHexVersion.100[!dt$HEXversion %in% c('hex-60','hex-100','hex-200')] <- -1
mHexVersion.200[!dt$HEXversion %in% c('hex-60','hex-100','hex-200')] <- -1

## big5
table(dt$Big5version, useNA = 'a')
mBig5Version.neo <- mBig5Version.ipip <- mBig5Version.bfi <- mBig5Version.bfas <- mBig5Version.short <- rep(0, nrow(dt))
mBig5Version.bfi[dt$Big5version %in% c('bfi','bfi-2','bfi-k','bfi-soep')] <- 1
mBig5Version.ipip[dt$Big5version %in% c('ipip', 'ipip-100', 'ipip-120', 'ipip-50', 'mini-ipip')] <- 1
mBig5Version.bfas[dt$Big5version %in% c('bfas')] <- 1
mBig5Version.neo[dt$Big5version %in% c('neo-ffi', 'neo-ffi (ad hoc)', 'neo-ffi-20', 'neo-ffi-3', 'neo-pi-r', 'neo-pi-3', 'ipip-neo-120', 'ipip-neo-300')] <- 1
mBig5Version.short[dt$Big5version %in% c('tipi', 'fipi', 'bfi-10')] <- 1
# use effect coding
mBig5Version.neo[mBig5Version.neo==0 & mBig5Version.ipip==0 & mBig5Version.bfi==0 & mBig5Version.bfas==0 & mBig5Version.short==0] <- -1
mBig5Version.ipip[mBig5Version.neo==0 & mBig5Version.ipip==0 & mBig5Version.bfi==0 & mBig5Version.bfas==0 & mBig5Version.short==0] <- -1
mBig5Version.bfi[mBig5Version.neo==0 & mBig5Version.ipip==0 & mBig5Version.bfi==0 & mBig5Version.bfas==0 & mBig5Version.short==0] <- -1
mBig5Version.bfas[mBig5Version.neo==0 & mBig5Version.ipip==0 & mBig5Version.bfi==0 & mBig5Version.bfas==0 & mBig5Version.short==0] <- -1
mBig5Version.short[mBig5Version.neo==0 & mBig5Version.ipip==0 & mBig5Version.bfi==0 & mBig5Version.bfas==0 & mBig5Version.short==0] <- -1

### compare self (and mixed) versus other ratings
table(dt$RatingTypeX, useNA = 'a')
table(dt$RatingTypeY, useNA = 'a')
table(dt$RatingTypeX, dt$RatingTypeY, useNA = 'a')
mType.obs <- mType.mixed <- rep(0, nrow(dt))
mType.obs[dt$RatingTypeX=='or' & dt$RatingTypeY=='or']  <- 1 
mType.mixed[(dt$RatingTypeX=='sr' & dt$RatingTypeY=='or') | (dt$RatingTypeX=='or' & dt$RatingTypeY=='sr')]  <- 1 
# ignore type.mixed, only 30 effects


### effect-coded moderators for meta regression
moderators <- cbind(mType.obs, 
                    mHexVersion.60, mHexVersion.100, mHexVersion.200, 
                    mBig5Version.neo, mBig5Version.ipip, mBig5Version.bfi, mBig5Version.bfas, mBig5Version.short)


### binary moderators (to obtain estm by mod level)
bModerators <- data.frame(apply(moderators, 2, function(x) ifelse(x==1,1,0)))
bModerators$mType.self <- ifelse(bModerators$mType.obs==0, 1, 0)
bModerators$mHexVersion.Other <- ifelse(rowSums(bModerators[,c('mHexVersion.60','mHexVersion.100','mHexVersion.200')])==0, 1, 0)
bModerators$mBig5Version.Other <- ifelse(rowSums(bModerators[,c('mBig5Version.neo','mBig5Version.ipip','mBig5Version.bfi','mBig5Version.bfas','mBig5Version.short')])==0, 1, 0)



########## moderator analyses (estm by mod level)

# store resutls
res.mod <- matrix(NA, nrow = 1, ncol=31)
colnames(res.mod) <- c('pred','cat','mod','k','n',
                   'estm','se','p','I2','I2l','I2u','Q','pQ','tau2',
                   'cEstm','cSE','cP','cI2','cI2l','cI2u','cQ','cPQ','cTau2',
                   'beggTau', 'beggP', 'eggerZ', 'eggerP', 'tfK','tfKp','tfaEstm','tfaEstmP')
res.mod <- data.frame(res.mod)

cnt <- 0
for(h in 1:length(hex)){
  for(c in 1:length(big5)){
    for(m in 1:ncol(bModerators)){
      smod <- colnames(bModerators)[m]
      cmod <- bModerators[,m]
      
      cnt <- cnt + 1 
      print(paste(hex[h], big5[c], smod))
      
      # get data
      subset <- ( cmod == 1 &
                  ((dt$Predictor==hex[h] & dt$Criterion == big5[c]) | (dt$Predictor==big5[c] & dt$Criterion == hex[h]) ))

      # further select depending on mod
      if(grepl('mBig5Version',smod)){
        subset <- subset & (
            dt$Big5versionMult == 0 & (
                ((is.na(dt$Aggregated) | dt$Aggregated == 0) & 
                   (
                     (is.na(dt$HEXversionMult) | dt$HEXversionMult == 0) |
                       (is.na(dt$RatingTypeMult) | dt$RatingTypeMult == 0)
                   )
                ) |
                ((!is.na(dt$Aggregated) & dt$Aggregated == 1) & 
                   (
                     (!is.na(dt$HEXversionMult) & dt$HEXversionMult == 1) |
                       (!is.na(dt$RatingTypeMult) & dt$RatingTypeMult == 1)
                   )
                )
            ))          
        cdata <- subset(dt, subset)
        tt <- table(cdata$unique.id)
        muids <- names(tt)[tt>1]
        if(length(muids) > 0){
          killids <- c(unlist(sapply(muids, FUN=dropIdsBig5, cdata=cdata)))
          cdata <- cdata[!cdata$X %in% killids,]
        }
        
      }else if(grepl('mHexVersion',smod)){
        subset <- subset & 
          (dt$HEXversionMult == 0 & (
              ((is.na(dt$Aggregated) | dt$Aggregated == 0) & 
                   (
                     (is.na(dt$Big5versionMult) | dt$Big5versionMult == 0) |
                       (is.na(dt$RatingTypeMult) | dt$RatingTypeMult == 0)
                   )
                ) |
                ((!is.na(dt$Aggregated) & dt$Aggregated == 1) & 
                   (
                     (!is.na(dt$Big5versionMult) & dt$Big5versionMult == 1) |
                       (!is.na(dt$RatingTypeMult) & dt$RatingTypeMult == 1)
                   )
                )
          ))
        cdata <- subset(dt, subset)
        tt <- table(cdata$unique.id)
        muids <- names(tt)[tt>1]
        if(length(muids) > 0){
          killids <- c(unlist(sapply(muids, FUN=dropIdsHex, cdata=cdata)))
          cdata <- cdata[!cdata$X %in% killids,]
        }
        
      }else if(grepl('mType',smod)){
        subset <- subset & 
          (dt$RatingTypeMult == 0 & (
            ((is.na(dt$Aggregated) | dt$Aggregated == 0) & 
               (
                 (is.na(dt$Big5versionMult) | dt$Big5versionMult == 0) |
                   (is.na(dt$HEXversionMult) | dt$HEXversionMult == 0)
               )
            ) |
              ((!is.na(dt$Aggregated) & dt$Aggregated == 1) & 
                 (
                   (!is.na(dt$Big5versionMult) & dt$Big5versionMult == 1) |
                     (!is.na(dt$HEXversionMult) & dt$HEXversionMult == 1)
                 )
              )
          ))
        cdata <- subset(dt, subset)
        tt <- table(cdata$unique.id)
        muids <- names(tt)[tt>1]
        if(length(muids) > 0){
          killids <- c(unlist(sapply(muids, FUN=dropIdsSO, cdata=cdata)))
          cdata <- cdata[!cdata$X %in% killids,]
        }       
        
      }else{
        stop(paste('moderator unkown',smod))
      }

      
      # do MA
      cMA <- doActualMA(cdata, hex[h], big5[c])
      res.mod[cnt, ] <- cMA[[1]]
      res.mod[cnt, 3] <- smod
      
    }
  }
}



### show results


res.mod[,1:8]



########## meta regressions

res.hex.mod <- matrix(NA, nrow = (6*5/2), ncol=39)
colnames(res.hex.mod) <- c('pred','crit','k','n','I2','R2','Qm','pQm','tau2',
                       'intrcpt','mType.obs',
                       'mHexVersion.60', 'mHexVersion.100', 'mHexVersion.200', 
                       'mBig5Version.neo', 'mBig5Version.ipip', 'mBig5Version.bfi', 'mBig5Version.bfas', 'mBig5Version.short',
                       'Zintrcpt','ZmType.obs','ZmHexVersion.60', 'ZmHexVersion.100','ZmHexVersion.200', 'ZmBig5Version.neo', 'ZmBig5Version.ipip', 'ZmBig5Version.bfi', 'ZmBig5Version.bfas', 'ZmBig5Version.short',
                       'pintrcpt','pmType.obs','pmHexVersion.60', 'pmHexVersion.100', 'pmHexVersion.200', 'pmBig5Version.neo', 'pmBig5Version.ipip', 'pmBig5Version.bfi', 'pmBig5Version.bfas', 'pmBig5Version.short')
res.hex.mod <- data.frame(res.hex.mod)

cnt <- 0
for(h in 1:length(hex)){
  for(c in 1:length(big5)){
    
    subset <- (dt$Predictor==hex[h] & dt$Criterion == big5[c] | 
              dt$Predictor==big5[c] & dt$Criterion == hex[h]) & 
              # exclude agg=1
              (is.na(dt$Aggregated) | dt$Aggregated == 0) & 
              # exclude mixed ratings
              !((dt$RatingTypeX=='sr' & dt$RatingTypeY=='or') | (dt$RatingTypeX=='or' & dt$RatingTypeY=='sr'))
      
    
    cnt <- cnt + 1

    res.hex.mod[cnt, 1] <- hex[h]
    res.hex.mod[cnt, 2] <- big5[c]
    res.hex.mod[cnt, 3] <- nrow(subset(dt, subset))
    res.hex.mod[cnt, 4] <- sum(subset(dt, subset)$n)
    
    if(sum(subset, na.rm = T) > 0)
    {
      # corrected 
      pmma <- rma(r.c, v.c, weights=n, data=subset(dt, subset), method="HS", mods = subset(moderators, subset), slab = unique.id)
      res.hex.mod[cnt, 5] <- round(pmma$I2, 5)
      res.hex.mod[cnt, 6] <- round(pmma$R2, 5)
      res.hex.mod[cnt, 7] <- round(pmma$QM, 5) # test of moderators
      res.hex.mod[cnt, 8] <- round(pmma$QMp, 5)
      res.hex.mod[cnt, 9] <- round(pmma$tau2, 5)
      res.hex.mod[cnt, rownames(pmma$b)] <- round(pmma$b,5)
      res.hex.mod[cnt, paste('Z',rownames(pmma$b),sep='')] <- round(pmma$zval,5)
      res.hex.mod[cnt, paste('p',rownames(pmma$b),sep='')] <- round(pmma$pval,5)
      
    }
  }
}


### show results

res.hex.mod[,1:8]

res.hex.mod[,c(1,2,9:17)]
res.hex.mod[,c(1,2,27:35)]






########## meta regressions, seperate by moderator variable to obtain Q by mod

res.hex.mod.sep <- matrix(NA, nrow = (6*5/2), ncol=10)
colnames(res.hex.mod.sep) <- c('pred','crit','mod','k','n','I2','R2','Qm','pQm','tau2')
res.hex.mod.sep <- data.frame(res.hex.mod.sep)
cModerators <- list(
  'so'=c('mType.obs'),
  'hexversion'=c('mHexVersion.60','mHexVersion.100','mHexVersion.200'),
  'big5version'=c('mBig5Version.neo','mBig5Version.ipip','mBig5Version.bfi','mBig5Version.bfas','mBig5Version.short')
)
cnt <- 0
for(h in 1:length(hex)){
  for(c in 1:length(big5)){
    for(m in 1:length(cModerators)){
      
      smod <- names(cModerators)[m]
      cmod <- bModerators[,colnames(bModerators) %in% cModerators[[m]]]

      # get data
      subset <- ((dt$Predictor==hex[h] & dt$Criterion == big5[c]) | (dt$Predictor==big5[c] & dt$Criterion == hex[h]) ) 

      # further select depending on mod
      if(grepl('big5version',smod)){
        subset <- subset & (
          dt$Big5versionMult == 0 & (
            ((is.na(dt$Aggregated) | dt$Aggregated == 0) & 
               (
                 (is.na(dt$HEXversionMult) | dt$HEXversionMult == 0) |
                   (is.na(dt$RatingTypeMult) | dt$RatingTypeMult == 0)
               )
            ) |
              ((!is.na(dt$Aggregated) & dt$Aggregated == 1) & 
                 (
                   (!is.na(dt$HEXversionMult) & dt$HEXversionMult == 1) |
                     (!is.na(dt$RatingTypeMult) & dt$RatingTypeMult == 1)
                 )
              )
          ))          
        cdata <- subset(dt, subset)
        cmod <- subset(cmod, subset)
        tt <- table(cdata$unique.id)
        muids <- names(tt)[tt>2]
        if(length(muids) > 0){
          killids <- c(unlist(sapply(muids, FUN=dropIdsBig5, cdata=cdata)))
          cmod <- cmod[!cdata$X %in% killids,]
          cdata <- cdata[!cdata$X %in% killids,]
        }
      }else if(grepl('hexversion',smod)){
        subset <- subset & 
          (dt$HEXversionMult == 0 & (
            ((is.na(dt$Aggregated) | dt$Aggregated == 0) & 
               (
                 (is.na(dt$Big5versionMult) | dt$Big5versionMult == 0) |
                   (is.na(dt$RatingTypeMult) | dt$RatingTypeMult == 0)
               )
            ) |
              ((!is.na(dt$Aggregated) & dt$Aggregated == 1) & 
                 (
                   (!is.na(dt$Big5versionMult) & dt$Big5versionMult == 1) |
                     (!is.na(dt$RatingTypeMult) & dt$RatingTypeMult == 1)
                 )
              )
          ))
        cdata <- subset(dt, subset)
        cmod <- subset(cmod, subset)
        tt <- table(cdata$unique.id)
        muids <- names(tt)[tt>2]
        if(length(muids) > 0){
          killids <- c(unlist(sapply(muids, FUN=dropIdsHex, cdata=cdata)))
          cmod <- cmod[!cdata$X %in% killids,]
          cdata <- cdata[!cdata$X %in% killids,]
        }
        
      }else if(grepl('so',smod)){
        subset <- subset & 
          (dt$RatingTypeMult == 0 & (
            ((is.na(dt$Aggregated) | dt$Aggregated == 0) & 
               (
                 (is.na(dt$Big5versionMult) | dt$Big5versionMult == 0) |
                   (is.na(dt$HEXversionMult) | dt$HEXversionMult == 0)
               )
            ) |
              ((!is.na(dt$Aggregated) & dt$Aggregated == 1) & 
                 (
                   (!is.na(dt$Big5versionMult) & dt$Big5versionMult == 1) |
                     (!is.na(dt$HEXversionMult) & dt$HEXversionMult == 1)
                 )
              )
          ))
        cdata <- subset(dt, subset)
        cmod <- subset(cmod, subset)
        tt <- table(cdata$unique.id)
        muids <- names(tt)[tt>1]
        if(length(muids) > 0){
          killids <- c(unlist(sapply(muids, FUN=dropIdsSO, cdata=cdata)))
          cmod <- cmod[!cdata$X %in% killids]
          cdata <- cdata[!cdata$X %in% killids,]
        }       
        

      }else{
        stop(paste('moderator unkown',smod))
      }
      
      
      
      cnt <- cnt + 1
      
      res.hex.mod.sep[cnt, 1] <- hex[h]
      res.hex.mod.sep[cnt, 2] <- big5[c]
      res.hex.mod.sep[cnt, 3] <- smod
      res.hex.mod.sep[cnt, 4] <- nrow(cdata)
      res.hex.mod.sep[cnt, 5] <- sum(cdata$n)
      
      if(sum(subset, na.rm = T) > 0)
      {
        # corrected 
        pmma <- rma(r.c, v.c, weights=n, data=cdata, method="HS", mods = cmod, slab = unique.id)
        res.hex.mod.sep[cnt, 6] <- round(pmma$I2, 5)
        res.hex.mod.sep[cnt, 7] <- round(pmma$R2, 5)
        res.hex.mod.sep[cnt, 8] <- round(pmma$QM, 5) # test of moderators
        res.hex.mod.sep[cnt, 9] <- round(pmma$QMp, 5)
        res.hex.mod.sep[cnt, 10] <- round(pmma$tau2, 5)
        
      }
    }
  }
}


### show results

res.hex.mod.sep





############ single regressions with contrast coding for ffm inventories


### hex-hh big5-ag

table(dt$Big5version, useNA = 'a')
sNEO  <- c('neo-ffi', 'neo-ffi (ad hoc)', 'neo-ffi-20', 'neo-ffi-3', 'neo-pi-r', 'neo-pi-3', 'ipip-neo-120', 'ipip-neo-300')
sBFI  <- c('bfi','bfi-2','bfi-soep','bfi-k')
sIPIP <- c('ipip', 'ipip-100', 'ipip-120', 'ipip-50', 'mini-ipip')
sBFAS <- c('bfas')
sOth  <- unique(dt$Big5version)[!unique(dt$Big5version) %in% c(sNEO,sBFI,sIPIP,sBFAS)]   # merge other and short 

c.neo.bfiipip <- c.bfiipip.bfasoth <- c.bfi.ipip <- c.bfas.oth <-  rep(0, nrow(dt))

# neo vs bfi/ipip
c.neo.bfiipip[dt$Big5version %in% sNEO] <- 2/3
c.neo.bfiipip[dt$Big5version %in% c(sBFI,sIPIP)] <- -1/3

# bfi/ipip vs bfas/oth
c.bfiipip.bfasoth[dt$Big5version %in% c(sBFI,sIPIP)] <- 1/4
c.bfiipip.bfasoth[dt$Big5version %in% c(sBFAS,sOth)] <- -1/4

# ipip vs bfi
c.bfi.ipip[dt$Big5version %in% sBFI] <- 1/2
c.bfi.ipip[dt$Big5version %in% sIPIP] <- -1/2

# bfas vs oth
c.bfas.oth[dt$Big5version %in% sBFAS] <- 1/2
c.bfas.oth[dt$Big5version %in% sOth] <- -1/2


contrasts <- cbind(c.neo.bfiipip, c.bfiipip.bfasoth,  c.bfi.ipip,  c.bfas.oth)




subset <- (dt$Predictor=='hex hh' & dt$Criterion == 'big5 ag' | 
             dt$Predictor=='big5 ag' & dt$Criterion =='hex hh') & 
  # exclude agg=1
  (is.na(dt$Aggregated) | dt$Aggregated == 0) & 
  # exclude mixed ratings
  !((dt$RatingTypeX=='sr' & dt$RatingTypeY=='or') | (dt$RatingTypeX=='or' & dt$RatingTypeY=='sr'))


pmma.hhag <- rma(r.c, v.c, weights=n, data=subset(dt, subset), method="HS", mods = subset(contrasts, subset), slab = unique.id)




### hex-ag big5-ag and   hex-op big5-op

table(dt$Big5version, useNA = 'a')
sNEO  <- c('neo-ffi', 'neo-ffi (ad hoc)', 'neo-ffi-20', 'neo-ffi-3', 'neo-pi-r', 'neo-pi-3', 'ipip-neo-120', 'ipip-neo-300')
sBFI  <- c('bfi','bfi-2','bfi-soep','bfi-k')
sIPIP <- c('ipip', 'ipip-100', 'ipip-120', 'ipip-50', 'mini-ipip')
sBFAS <- c('bfas')
sOth  <- unique(dt$Big5version)[!unique(dt$Big5version) %in% c(sNEO,sBFI,sIPIP,sBFAS)]   # merge other and short 

c.ipip.bfineo <- c.neobfi.bfasoth <- c.neo.ipip <- c.bfas.oth <-  rep(0, nrow(dt))

# ipip vs neo/bfi
c.ipip.bfineo[dt$Big5version %in% sIPIP] <- 2/3
c.ipip.bfineo[dt$Big5version %in% c(sNEO,sBFI)] <- -1/3

# neo/bfi vs bfas/oth
c.neobfi.bfasoth[dt$Big5version %in% c(sNEO,sBFI)] <- 1/4
c.neobfi.bfasoth[dt$Big5version %in% c(sBFAS,sOth)] <- -1/4

# neo vs bfi
c.neo.ipip[dt$Big5version %in% sBFI] <- 1/2
c.neo.ipip[dt$Big5version %in% sIPIP] <- -1/2

# bfas vs oth
c.bfas.oth[dt$Big5version %in% sBFAS] <- 1/2
c.bfas.oth[dt$Big5version %in% sOth] <- -1/2


contrasts <- cbind(c.ipip.bfineo, c.neobfi.bfasoth,  c.neo.ipip,  c.bfas.oth)


##  ag

subset <- (dt$Predictor=='hex ag' & dt$Criterion == 'big5 ag' | 
             dt$Predictor=='big5 ag' & dt$Criterion =='hex ag') & 
  # exclude agg=1
  (is.na(dt$Aggregated) | dt$Aggregated == 0) & 
  # exclude mixed ratings
  !((dt$RatingTypeX=='sr' & dt$RatingTypeY=='or') | (dt$RatingTypeX=='or' & dt$RatingTypeY=='sr'))


pmma.ag <- rma(r.c, v.c, weights=n, data=subset(dt, subset), method="HS", mods = subset(contrasts, subset), slab = unique.id)



##  op

subset <- (dt$Predictor=='hex op' & dt$Criterion == 'big5 op' | 
             dt$Predictor=='big5 op' & dt$Criterion =='hex op') & 
  # exclude agg=1
  (is.na(dt$Aggregated) | dt$Aggregated == 0) & 
  # exclude mixed ratings
  !((dt$RatingTypeX=='sr' & dt$RatingTypeY=='or') | (dt$RatingTypeX=='or' & dt$RatingTypeY=='sr'))


pmma.op <- rma(r.c, v.c, weights=n, data=subset(dt, subset), method="HS", mods = subset(contrasts, subset), slab = unique.id)



