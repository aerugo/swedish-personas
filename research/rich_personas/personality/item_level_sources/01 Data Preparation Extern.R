################################################################################
######################## 01 Data Preparation Extern ############################
################################################################################

#### 1) Preparations -----------------------------------------------------------

## Load packages
library(tidyverse)
library(psych)
library(readxl)
library(careless)

input <- "..."
setwd(input)

## Load dataset
load("percival_raw.RData")


#### 2) Drop people base on exclusion criteria ---------------------------------

## Drop data from assessments with low data quality
percival_raw$flag_bfas <- ifelse(longstring(select(percival_raw, starts_with("bfas"))) > 32, 
                             1, 0)
percival_raw$flag_swls <- ifelse(longstring(select(percival_raw, starts_with("swls"))) > 4, 
                             1, 0)
percival_raw$flag_rses <- ifelse(longstring(select(percival_raw, starts_with("rses"))) > 8, 
                             1, 0)

filtered <- percival_raw %>% filter(rowSums(select(percival_raw, contains("flag_"))) <= 1)

## Number of dropped assessments
nrow(percival_raw) - nrow(filtered)

## Only participants who completed T1
filtered_W1 <- filtered  %>% filter(survey_wave == 1 & survey_progress == 100)

filtered_W234 <- percival_raw %>% filter(survey_wave != 1 & survey_id %in% filtered_W1$survey_id &
                                  survey_progress == 100)
raw <- bind_rows(filtered_W1, filtered_W234)

# Number of dropped participants 
length(unique(filtered$survey_id)) - length(unique(raw$survey_id))



#### 3) Reverse-code items -----------------------------------------------------

###### 3.1 BFAS / BFAS-S -------------------------------------------------------

## Assertiveness
raw$bfas_assertiveness_03 <- 6 - raw$bfas_assertiveness_03
raw$bfas_assertiveness_05 <- 6 - raw$bfas_assertiveness_05
raw$bfas_assertiveness_08 <- 6 - raw$bfas_assertiveness_08
raw$bfas_assertiveness_10 <- 6 - raw$bfas_assertiveness_10

## Compassion
raw$bfas_compassion_01 <- 6 - raw$bfas_compassion_01
raw$bfas_compassion_04 <- 6 - raw$bfas_compassion_04
raw$bfas_compassion_06 <- 6 - raw$bfas_compassion_06
raw$bfas_compassion_07 <- 6 - raw$bfas_compassion_07
raw$bfas_compassion_09 <- 6 - raw$bfas_compassion_09

## Enthusiasm
raw$bfas_enthusiasm_02 <- 6 - raw$bfas_enthusiasm_02
raw$bfas_enthusiasm_03 <- 6 - raw$bfas_enthusiasm_03
raw$bfas_enthusiasm_04 <- 6 - raw$bfas_enthusiasm_04
raw$bfas_enthusiasm_06 <- 6 - raw$bfas_enthusiasm_06
raw$bfas_enthusiasm_07 <- 6 - raw$bfas_enthusiasm_07

## Industriousness
raw$bfas_industriousness_02 <- 6 - raw$bfas_industriousness_02
raw$bfas_industriousness_03 <- 6 - raw$bfas_industriousness_03
raw$bfas_industriousness_04 <- 6 - raw$bfas_industriousness_04
raw$bfas_industriousness_06 <- 6 - raw$bfas_industriousness_06
raw$bfas_industriousness_09 <- 6 - raw$bfas_industriousness_09
raw$bfas_industriousness_10 <- 6 - raw$bfas_industriousness_10

## Intellect
raw$bfas_intellect_02 <- 6 - raw$bfas_intellect_02
raw$bfas_intellect_05 <- 6 - raw$bfas_intellect_05
raw$bfas_intellect_06 <- 6 - raw$bfas_intellect_06
raw$bfas_intellect_09 <- 6 - raw$bfas_intellect_09

## Openness
raw$bfas_openness_05 <- 6 - raw$bfas_openness_05
raw$bfas_openness_06 <- 6 - raw$bfas_openness_06
raw$bfas_openness_08 <- 6 - raw$bfas_openness_08
raw$bfas_openness_09 <- 6 - raw$bfas_openness_09

## Orderliness
raw$bfas_orderliness_01 <- 6 - raw$bfas_orderliness_01
raw$bfas_orderliness_05 <- 6 - raw$bfas_orderliness_05
raw$bfas_orderliness_07 <- 6 - raw$bfas_orderliness_07
raw$bfas_orderliness_08 <- 6 - raw$bfas_orderliness_08

## Politeness
raw$bfas_politeness_02 <- 6 - raw$bfas_politeness_02
raw$bfas_politeness_04 <- 6 - raw$bfas_politeness_04
raw$bfas_politeness_07 <- 6 - raw$bfas_politeness_07
raw$bfas_politeness_08 <- 6 - raw$bfas_politeness_08
raw$bfas_politeness_09 <- 6 - raw$bfas_politeness_09
raw$bfas_politeness_10 <- 6 - raw$bfas_politeness_10

## Volatility
raw$bfas_volatility_02 <- 6 - raw$bfas_volatility_02
raw$bfas_volatility_04 <- 6 - raw$bfas_volatility_04
raw$bfas_volatility_06 <- 6 - raw$bfas_volatility_06
raw$bfas_volatility_08 <- 6 - raw$bfas_volatility_08

## Withdrawl
raw$bfas_withdrawal_01 <- 6 - raw$bfas_withdrawal_01
raw$bfas_withdrawal_03 <- 6 - raw$bfas_withdrawal_03
raw$bfas_withdrawal_05 <- 6 - raw$bfas_withdrawal_05
raw$bfas_withdrawal_08 <- 6 - raw$bfas_withdrawal_08


####### 3.2 RSES ---------------------------------------------------------------

raw$rses_02 <- 6 - raw$rses_02
raw$rses_05 <- 6 - raw$rses_05
raw$rses_06 <- 6 - raw$rses_06
raw$rses_08 <- 6 - raw$rses_08
raw$rses_09 <- 6 - raw$rses_09


#### 4) Compute scale scores ---------------------------------------------------

###### 4.1 BFAS ----------------------------------------------------------------

## Facets
raw$bfas_assertiveness <- rowMeans(select(raw, starts_with("bfas_assertiveness_")))
raw$bfas_compassion <- rowMeans(select(raw, starts_with("bfas_compassion_")))
raw$bfas_enthusiasm <- rowMeans(select(raw, starts_with("bfas_enthusiasm_")))
raw$bfas_industriousness <- rowMeans(select(raw, starts_with("bfas_industriousness_")))
raw$bfas_intellect <- rowMeans(select(raw, starts_with("bfas_intellect_")))
raw$bfas_openness <- rowMeans(select(raw, starts_with("bfas_openness_")))
raw$bfas_orderliness <- rowMeans(select(raw, starts_with("bfas_orderliness_")))
raw$bfas_politeness <- rowMeans(select(raw, starts_with("bfas_politeness_")))
raw$bfas_volatility <- rowMeans(select(raw, starts_with("bfas_volatility_")))
raw$bfas_withdrawal <- rowMeans(select(raw, starts_with("bfas_withdrawal_")))

## Domains
raw$bfas_extra <- rowMeans(select(raw, starts_with("bfas_assertiveness_"), 
                                  starts_with("bfas_enthusiasm_")))
raw$bfas_consc <- rowMeans(select(raw, starts_with("bfas_industriousness_"), 
                                  starts_with("bfas_orderliness_")))
raw$bfas_agree <- rowMeans(select(raw, starts_with("bfas_compassion_"), 
                                  starts_with("bfas_politeness_")))
raw$bfas_neuro <- rowMeans(select(raw, starts_with("bfas_volatility_"), 
                                  starts_with("bfas_withdrawal_")))
raw$bfas_open <- rowMeans(select(raw, starts_with("bfas_intellect_"), 
                                  starts_with("bfas_openness_")))

####### 4.2 BFAS-S -------------------------------------------------------------

## Facets
raw$bfas.s_assertiveness <- rowMeans(data.frame(raw$bfas_assertiveness_01, raw$bfas_assertiveness_03, 
                                                raw$bfas_assertiveness_05, raw$bfas_assertiveness_06))
raw$bfas.s_compassion <- rowMeans(data.frame(raw$bfas_compassion_02, raw$bfas_compassion_03, 
                                             raw$bfas_compassion_04, raw$bfas_compassion_08))
raw$bfas.s_enthusiasm <- rowMeans(data.frame(raw$bfas_enthusiasm_03, raw$bfas_enthusiasm_04, 
                                             raw$bfas_enthusiasm_05, raw$bfas_enthusiasm_07))
raw$bfas.s_industriousness <- rowMeans(data.frame(raw$bfas_industriousness_02, raw$bfas_industriousness_03, 
                                             raw$bfas_industriousness_04, raw$bfas_industriousness_10))
raw$bfas.s_intellect <- rowMeans(data.frame(raw$bfas_intellect_01, raw$bfas_intellect_02, 
                                             raw$bfas_intellect_03, raw$bfas_intellect_06))
raw$bfas.s_openness <- rowMeans(data.frame(raw$bfas_openness_03, raw$bfas_openness_08, 
                                             raw$bfas_openness_09, raw$bfas_openness_10))
raw$bfas.s_orderliness <- rowMeans(data.frame(raw$bfas_orderliness_02, raw$bfas_orderliness_03, 
                                             raw$bfas_orderliness_07, raw$bfas_orderliness_09))
raw$bfas.s_politeness <- rowMeans(data.frame(raw$bfas_politeness_02, raw$bfas_politeness_06, 
                                              raw$bfas_politeness_07, raw$bfas_politeness_08))
raw$bfas.s_volatility <- rowMeans(data.frame(raw$bfas_volatility_01, raw$bfas_volatility_09, 
                                              raw$bfas_volatility_08, raw$bfas_volatility_10))
raw$bfas.s_withdrawal <- rowMeans(data.frame(raw$bfas_withdrawal_05, raw$bfas_withdrawal_06, 
                                              raw$bfas_withdrawal_08, raw$bfas_withdrawal_09))

## Domains
raw$bfas.s_extra <- rowMeans(data.frame(raw$bfas_assertiveness_01, raw$bfas_assertiveness_03, 
                                        raw$bfas_assertiveness_05, raw$bfas_assertiveness_06, 
                                        raw$bfas_enthusiasm_03, raw$bfas_enthusiasm_04, 
                                        raw$bfas_enthusiasm_05, raw$bfas_enthusiasm_07))
raw$bfas.s_consc <- rowMeans(data.frame(raw$bfas_industriousness_02, raw$bfas_industriousness_03, 
                                        raw$bfas_industriousness_04, raw$bfas_industriousness_10,
                                        raw$bfas_orderliness_02, raw$bfas_orderliness_03, 
                                        raw$bfas_orderliness_07, raw$bfas_orderliness_09))
raw$bfas.s_agree <- rowMeans(data.frame(raw$bfas_compassion_02, raw$bfas_compassion_03, 
                                        raw$bfas_compassion_04, raw$bfas_compassion_08,
                                        raw$bfas_politeness_02, raw$bfas_politeness_06, 
                                        raw$bfas_politeness_07, raw$bfas_politeness_08))
raw$bfas.s_neuro <- rowMeans(data.frame(raw$bfas_volatility_01, raw$bfas_volatility_09, 
                                        raw$bfas_volatility_08, raw$bfas_volatility_10,
                                        raw$bfas_withdrawal_05, raw$bfas_withdrawal_06, 
                                        raw$bfas_withdrawal_08, raw$bfas_withdrawal_09))
raw$bfas.s_open <- rowMeans(data.frame(raw$bfas_intellect_01, raw$bfas_intellect_02, 
                                       raw$bfas_intellect_03, raw$bfas_intellect_06,
                                       raw$bfas_openness_03, raw$bfas_openness_08, 
                                       raw$bfas_openness_09, raw$bfas_openness_10))


####### 4.3 RSES ---------------------------------------------------------------

raw$rses <- rowMeans(select(raw, starts_with("rses_")))

####### 4.4 SWLS ---------------------------------------------------------------

raw$swls <- rowMeans(select(raw, starts_with("swls_")))


####### 4.5 Political orientation ----------------------------------------------

raw$pol <- as.numeric(raw$demo_politicalOrientation)



#### 5) Create wide-format -----------------------------------------------------

## Create wide format

wide <- raw %>% pivot_wider(
  names_from = "survey_wave", 
  values_from = c(-survey_id, -survey_wave), 
  names_glue = "W{survey_wave}_{.value}"
)

## Use language at W1 as decisive language variable
wide$demo_language_survey <- wide$W1_demo_language_survey



#### 6) Export dataframe -------------------------------------------------------

long <- raw

setwd(input)
save(long, wide, file = "percival_clean.RData")

## Sample sizes at different assessment waves
w1 <- filter(long, survey_wave == "1" & !is.na(survey_start))
w2 <- filter(long, survey_wave == "2" & !is.na(survey_start))
w3 <- filter(long, survey_wave == "3" & !is.na(survey_start))
w4 <- filter(long, survey_wave == "4" & !is.na(survey_start))
w5 <- filter(long, survey_wave == "5" & !is.na(survey_start))