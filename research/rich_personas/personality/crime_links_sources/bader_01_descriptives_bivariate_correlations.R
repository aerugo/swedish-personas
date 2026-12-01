
# -------------------------------------------------------------------------
#
# POSAP crime
# Descriptives + Bivariate Correlations HEXACO
#
# -------------------------------------------------------------------------

options(scipen = 99999)
options(maxprint = 99999)

library(psych)


# load data ---------------------------------------------------------------

data <- read.csv('data-merged.csv',sep = ';', colClasses = c("pnr" = "character"))


# scales ------------------------------------------------------------------

# HEXACO
sHH <- paste0("HEXACO_hh", c("1R", "2", "3R", "4", "5R", "6R", "7R", "8","9R", "10"))
sEM <- paste0("HEXACO_emo", c("7R", "8", "3", "1", "5", "10R", "6", "2R", "9", "4R"))
sEX <- paste0("HEXACO_extra", c("9R", "8",  "5",  "10R", "7", "2R", "6","4", "3R", "1"))
sAG <- paste0("HEXACO_agree", c("7", "8", "4", "1R", "9R", "5", "6R", "10", "2", "3R"))
sCO <- paste0("HEXACO_consc", c("3", "9R", "8R", "5R", "2R", "10R", "7", "6", "4R", "1"))
sOP <- paste0("HEXACO_open", c("8R", "6", "10R", "3", "5R", "9", "7R", "4", "2", "1R"))
sHEXACO <- c(sHH, sEM, sEX, sAG, sCO, sOP)
sHEXACOtraits <- c("HH", "EM", "EX", "AG", "CO", "OP")



# data coverage -----------------------------------------------------------

# proportion of available data
coverage <- function(x) sum(!is.na(x))/length(x)
apply(data, 2, coverage)

# number of missing data
apply(data, 2, FUN = function(x) sum(is.na(x)))



# mean and SD -------------------------------------------------------------

descriptives.hexaco <- describe(data[, sHEXACOtraits])[, c('mean', 'sd')]


# bivariate correlations --------------------------------------------------

cor.hexaco <- cor(data[, sHEXACOtraits])



# confidence intervals ----------------------------------------------------

corr.test.hexaco <- corr.test(data[, sHEXACOtraits], adjust = 'none', alpha = .05, ci = TRUE)$ci
corr.test.hexaco$ci <- paste0('[', round(corr.test.hexaco$lower, 2),', ', round(corr.test.hexaco$upper, 2), ']')
ci.cor.hexaco <- cor.hexaco
ci.cor.hexaco[upper.tri(ci.cor.hexaco)] <- NA
ci.cor.hexaco[lower.tri(ci.cor.hexaco)] <- corr.test.hexaco$ci
diag(ci.cor.hexaco) <- NA
ci.cor.hexaco <- cbind(rep(NA, 6), rep(NA, 6), ci.cor.hexaco)



# reliability -------------------------------------------------------------

alphas <- c(psych::alpha(data[, sHH])$total$raw_alpha,
            psych::alpha(data[, sEM])$total$raw_alpha,
            psych::alpha(data[, sEX])$total$raw_alpha,
            psych::alpha(data[, sAG])$total$raw_alpha,
            psych::alpha(data[, sCO])$total$raw_alpha,
            psych::alpha(data[, sOP])$total$raw_alpha)


res.hh <- lavaan::sem(paste0('honhum =~ ', paste0(sHH, collapse = ' + ')), data = data)
res.em <- lavaan::sem(paste0('emot =~ ', paste0(sEM, collapse = ' + ')), data = data)
res.ex <- lavaan::sem(paste0('extra =~ ', paste0(sEX, collapse = ' + ')), data = data)
res.ag <- lavaan::sem(paste0('agree =~ ', paste0(sAG, collapse = ' + ')), data = data)
res.co <- lavaan::sem(paste0('cons =~ ', paste0(sCO, collapse = ' + ')), data = data)
res.op <- lavaan::sem(paste0('open =~ ', paste0(sOP, collapse = ' + ')), data = data)

omegas <- c(semTools::reliability(res.hh, what = 'omega'),
            semTools::reliability(res.em, what = 'omega'),
            semTools::reliability(res.ex, what = 'omega'), 
            semTools::reliability(res.ag, what = 'omega'), 
            semTools::reliability(res.co, what = 'omega'), 
            semTools::reliability(res.op, what = 'omega'))






# combine into table ------------------------------------------------------

final.table <- cbind(descriptives.hexaco, cor.hexaco)
final.table <- round(final.table, 2)
diag(final.table[, 3:8]) <- paste0(round(alphas, 2), ' ', round(omegas, 2))

final.table <- rbind(final.table[1,], ci.cor.hexaco[1,],
      final.table[2,], ci.cor.hexaco[2,],
      final.table[3,], ci.cor.hexaco[3,],
      final.table[4,], ci.cor.hexaco[4,],
      final.table[5,], ci.cor.hexaco[5,],
      final.table[6,], ci.cor.hexaco[6,])

