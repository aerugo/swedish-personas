
# -------------------------------------------------------------------------
#
# POSAP crime
# Logistic Regression Models HEXACO
#
# -------------------------------------------------------------------------

options(scipen = 99999)
options(maxprint = 99999)

library(psych)
library(dplyr)



# load data ---------------------------------------------------------------

data <- read.csv('data-merged.csv',sep = ';', colClasses = c("pnr" = "character"))


# functions ---------------------------------------------------------------


summarize <- function(res, digit = 2, intercept = TRUE){
  
  column.names <- c("term", "estimate", "std.error", "statistic", "p.value", "95% CI est", "OR", "95% CI OR", "90% CI OR")
  row.names <- names(res$coefficients)
  
  summary <- as.data.frame(matrix(nrow = length(row.names), ncol = length(column.names)))
  names(summary) <- column.names
  
  summary[, 'term'] <- row.names
  summary[, c("estimate", "std.error", "statistic")] <- round(summary(res)[['coefficients']][, 1:3], digit)
  summary[, "p.value"] <- round(summary(res)[['coefficients']][, 4], 3)
  
  # summarize CI in one column
  cintervals <- confint(res, level = .95)
  summary[, '95% CI est'] <- paste0('[', round(cintervals[, '2.5 %'], digit), ', ', round(cintervals[, '97.5 %'], digit), ']')

  # exponentiate results
  summary[, 'OR'] <- round(exp(summary[, 'estimate']), digit)

  exp.cintervals <- exp(cintervals)
  summary[, '95% CI OR'] <- paste0('[', round(exp.cintervals[, '2.5 %'], digit), ', ', round(exp.cintervals[, '97.5 %'], digit), ']')
  
  # 90% CI for OR
  exp.cintervals.90 <- exp(confint(res, level = .90))
  summary[, '90% CI OR'] <- paste0('[', round(exp.cintervals.90[, '5 %'], digit), ', ', round(exp.cintervals.90[, '95 %'], digit), ']')
  
  if(intercept == FALSE){
    summary <- summary[summary$term != '(Intercept)',] 
  }
  
  summary
}



# scales ------------------------------------------------------------------

sHEXACOtraits <- c("HH", "EM", "EX", "AG", "CO", "OP")

covariates <- list('AGE', 'GENDER', 
                   c('DESCENDANT', 'IMMIGRANT'),
                   c('CAPITAL', 'CENTRALJUTLAND', 'SOUTHERNDENMARK', 'ZEALAND'),
                   'URBAN',
                   'EDUCATION', 
                   c('EMPLOYED', 'NOTINWORKFORCE'),
                   'UNEMPLOYMENT_RATE_13Y', 'INCOME_20Y')

sHEXACOtraits.z <- paste0(sHEXACOtraits, '.z')


# standardize variables ---------------------------------------------------

data[, sHEXACOtraits.z] <- scale(data[, sHEXACOtraits])


# prepare covariates ------------------------------------------------------

# AGE
# no changes needed

# GENDER
data$GENDER <- case_when(data$GENDER == 'Female' ~ 0,
                         data$GENDER == 'Male' ~ 1)

# IMMI_STATUS (dummy coded, reference Danish)
data$DESCENDANT <- dummy.code(data$IMMI_STATUS, group = 'Descendant')
data$IMMIGRANT <- dummy.code(data$IMMI_STATUS, group = 'Immigrant')

# REGION (effects coded, reference Nothern Jutland)
data$CAPITAL <- case_when(data$REGION == 'Capital' ~ 1,
                          data$REGION == 'North Jutland' ~ -1,
                          .default = 0)

data$CENTRALJUTLAND <- case_when(data$REGION == 'Central Jutland' ~ 1,
                                 data$REGION == 'North Jutland' ~ -1,
                                 .default = 0)

data$SOUTHERNDENMARK <- case_when(data$REGION == 'Southern Denmark' ~ 1,
                                  data$REGION == 'North Jutland' ~ -1,
                                  .default = 0)

data$ZEALAND <- case_when(data$REGION == 'Zealand' ~ 1,
                          data$REGION == 'North Jutland' ~ -1,
                          .default = 0)


# URBAN AREA
data$URBAN <- case_when(data$MUNICIPALITY == 'Hovestadskommuner' ~ 1,
                        data$MUNICIPALITY == 'Storbykommuner' ~ 1,
                        .default = 0)



# EDUCATION (ordered variable treated as continous)
data$EDUCATION <- case_when(data$EDUCATION == 'Master doctoral or equivalent' ~ 5,
                            data$EDUCATION == 'Bachelor or equivalent' ~ 4,
                            data$EDUCATION == 'short circle tertiary' ~ 3,
                            data$EDUCATION == 'upper secondary' ~ 2,
                            data$EDUCATION == 'primary' ~ 1)

# EMPLOYMENT STATUS (dummy coding, reference unemployed)
data$EMPLOYED <- case_when(data$EMPLOYMENT_STATUS == 'employed' ~ 1,
                           data$EMPLOYMENT_STATUS == 'self-employed' ~ 1,
                           .default = 0)

data$NOTINWORKFORCE <- case_when(data$EMPLOYMENT_STATUS == 'not in the workforce' ~ 1,
                                 .default = 0)

# UNEMPLOYMENT RATE
# no changes needed

# INCOME
# no changes needed




# A) One HEXACO trait ----------------------------------------------------

# create model strings
allmodels <- paste0('CONVICTED_ALL_wo_C2 ~ ', sHEXACOtraits.z)

# run all models
mod.hexaco.simple <- lapply(allmodels, function(x) glm(as.formula(x), data = data, family = 'binomial'))

# summarize results
res.hexaco.simple <- lapply(mod.hexaco.simple, summarize)

# add model string and sample size
for(i in 1:length(res.hexaco.simple)){
  res.hexaco.simple[[i]]$model <- allmodels[i]
  res.hexaco.simple[[i]]$N <- nrow(mod.hexaco.simple[[i]]$model)
}

# bind all results
res.hexaco.simple <- bind_rows(res.hexaco.simple)

# just hexaco coefficients
res.hexaco.simple.subset <- res.hexaco.simple[res.hexaco.simple$term %in% sHEXACOtraits.z, ]



# B) One HEXACO trait + age + gender ---------------------------------------

# create model strings
allmodels <- paste0('CONVICTED_ALL_wo_C2 ~ ', paste0(sHEXACOtraits.z, ' + ', paste0(c('AGE', 'GENDER'), collapse = ' + ')))

# run all models
mod.hexaco.age.gender.simple <- lapply(allmodels, function(x) glm(as.formula(x), data = data, family = 'binomial'))

# show summary
lapply(mod.hexaco.age.gender.simple, summary)

# summarize results
res.hexaco.age.gender.simple <- lapply(mod.hexaco.age.gender.simple, summarize)

# add model string and sample size
for(i in 1:length(res.hexaco.age.gender.simple)){
  res.hexaco.age.gender.simple[[i]]$model <- allmodels[i]
  res.hexaco.age.gender.simple[[i]]$N <- nrow(mod.hexaco.age.gender.simple[[i]]$model)
}

# bind all results
res.hexaco.age.gender.simple <- bind_rows(res.hexaco.age.gender.simple)

# just hexaco coefficients
res.hexaco.age.gender.simple.subset <- res.hexaco.age.gender.simple[res.hexaco.age.gender.simple$term %in% sHEXACOtraits.z, ]



# C) One HEXACO trait + all covariates ------------------------------------

# create model strings
allmodels <- paste0('CONVICTED_ALL_wo_C2 ~ ', paste0(sHEXACOtraits.z, ' + ', paste0(unlist(covariates), collapse = ' + ')))

# run all models
mod.hexaco.cov.simple <- lapply(allmodels, function(x) glm(as.formula(x), data = data, family = 'binomial'))

# show summary
lapply(mod.hexaco.cov.simple, summary)

# summarize results
res.hexaco.cov.simple <- lapply(mod.hexaco.cov.simple, summarize)

# add model string and sample size
for(i in 1:length(res.hexaco.cov.simple)){
  res.hexaco.cov.simple[[i]]$model <- allmodels[i]
  res.hexaco.cov.simple[[i]]$N <- nrow(mod.hexaco.cov.simple[[i]]$model)
}

# bind all results
res.hexaco.cov.simple <- bind_rows(res.hexaco.cov.simple)

# just hexaco coefficients
res.hexaco.cov.simple.subset <- res.hexaco.cov.simple[res.hexaco.cov.simple$term %in% sHEXACOtraits.z, ]



# C) All HEXACO traits ----------------------------------------------------

mod.HEXACO.z <- glm(CONVICTED_ALL_wo_C2 ~ HH.z + EM.z + EX.z + AG.z + CO.z + OP.z, data = data, family = 'binomial')
res.HEXACO.z <- summarize(mod.HEXACO.z, intercept = TRUE)

res.HEXACO.z$model <- as.character(mod.HEXACO.z$call)[2]
res.HEXACO.z$N <- nrow(mod.HEXACO.z$model)

# just hexaco coefficients
res.HEXACO.z.subset <- res.HEXACO.z[res.HEXACO.z$term %in% sHEXACOtraits.z, ]





# D) All HEXACO traits + age + gender -------------------------------------

mod.HEXACO.age.gender.z <- glm(CONVICTED_ALL_wo_C2 ~ HH.z + EM.z + EX.z + AG.z + CO.z + OP.z + AGE + GENDER, data = data, family = 'binomial')
res.HEXACO.age.gender.z <- summarize(mod.HEXACO.age.gender.z, intercept = TRUE)

res.HEXACO.age.gender.z$model <- as.character(mod.HEXACO.age.gender.z$call)[2]
res.HEXACO.age.gender.z$N <- nrow(mod.HEXACO.age.gender.z$model)

# just hexaco coefficients
res.HEXACO.age.gender.z.subset <- res.HEXACO.age.gender.z[res.HEXACO.age.gender.z$term %in% sHEXACOtraits.z, ]



# E) All HEXACO traits + all covariates -----------------------------------

# create model strings
model <- paste0('CONVICTED_ALL_wo_C2 ~ ', paste0(c(sHEXACOtraits.z, unlist(covariates)), collapse = ' + '))

# run all models
mod.hexaco.cov.multiple <- glm(as.formula(model), data = data, family = 'binomial')

# summarize results
res.hexaco.cov.multiple <- summarize(mod.hexaco.cov.multiple)

# add model string and sample size
res.hexaco.cov.multiple$model <- model
res.hexaco.cov.multiple$N <- nrow(mod.hexaco.cov.multiple$model)

# just hexaco coefficients
res.hexaco.cov.multiple.subset <- res.hexaco.cov.multiple[res.hexaco.cov.multiple$term %in% sHEXACOtraits.z, ]







# combine into one table --------------------------------------------------

# add analysis identifier
res.hexaco.simple.subset$analysis <- 'A'
res.hexaco.age.gender.simple.subset$analysis <- 'B'
res.hexaco.cov.simple.subset$analysis <- 'C'
res.HEXACO.z.subset$analysis <- 'D'
res.HEXACO.age.gender.z.subset$analysis <- 'E'
res.hexaco.cov.multiple.subset$analysis <- 'F'

publicationTable <- rbind(
  res.hexaco.simple.subset,
  res.hexaco.age.gender.simple.subset,
  res.hexaco.cov.simple.subset,
  res.HEXACO.z.subset,
  res.HEXACO.age.gender.z.subset,
  res.hexaco.cov.multiple.subset
)


