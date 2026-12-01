
# -------------------------------------------------------------------------
#
# POSAP crime
# Compare HEXACO relations to different ICCS categories
#
# -------------------------------------------------------------------------

options(scipen = 99999)
options(maxprint = 99999)

library(psych)
library(ggplot2)
library(sjPlot)
library(viridis)
library(ggpubr)



# load data ---------------------------------------------------------------

data <- read.csv('data-merged.csv',sep = ';', colClasses = c("pnr" = "character"))



# functions ---------------------------------------------------------------

summarize <- function(res, digit = 2, intercept = TRUE){
  
  column.names <- c("term", "estimate", "std.error", "statistic", "p.value", "95% CI est lower", "95% CI est upper", "95% CI est", "OR", "95% CI OR lower", "95% CI OR upper", "95% CI OR", "1/OR")
  row.names <- names(res$coefficients)
  
  summary <- as.data.frame(matrix(nrow = length(row.names), ncol = length(column.names)))
  names(summary) <- column.names
  
  summary[, 'term'] <- row.names
  summary[, c("estimate", "std.error", "statistic", "p.value")] <- round(summary(res)[['coefficients']], digit)

  # summarize CI in one column
  cintervals <- confint(res, level = .95)
  summary[, '95% CI est'] <- paste0('[', round(cintervals[, '2.5 %'], digit), ', ', round(cintervals[, '97.5 %'], digit), ']')
  summary[, '95% CI est lower'] <- round(cintervals[, '2.5 %'], digit)
  summary[, '95% CI est upper'] <- round(cintervals[, '97.5 %'], digit)

  # exponentiate results
  summary[, 'OR'] <- round(exp(summary[, 'estimate']), digit)
  summary[, '1/OR'] <- round(1/exp(summary[, 'estimate']), digit)
  exp.cintervals <- exp(cintervals)
  summary[, '95% CI OR lower'] <- round(exp.cintervals[, '2.5 %'], digit)
  summary[, '95% CI OR upper'] <- round(exp.cintervals[, '97.5 %'], digit)
  summary[, '95% CI OR'] <- paste0('[', round(exp.cintervals[, '2.5 %'], digit), ', ', round(exp.cintervals[, '97.5 %'], digit), ']')
  

  if(intercept == FALSE){
    summary <- summary[summary$term != '(Intercept)',] 
  }
  
  summary
}


# scales ------------------------------------------------------------------

# HEXACO
sHEXACOtraits <- c("HH", "EM", "EX", "AG", "CO", "OP")
sHEXACOtraits.z <- paste0(sHEXACOtraits, '.z')

# crime categories
sCrimeCategories <- paste0('CONVICTED_iccs', c('1234','05', '07', '08', '09'))


# standardize variables ---------------------------------------------------

data[, sHEXACOtraits.z] <- scale(data[, sHEXACOtraits])



# SIMPLE LOGISTIC REGRESSION ----------------------------------------------


# one hexaco trait --------------------------------------------------------

modelFormulas <- as.vector(outer(sCrimeCategories, sHEXACOtraits.z, paste, sep = ' ~ '))

res.crime.categories <- as.data.frame(matrix(nrow = 1, ncol = 14))

for(i in 1:length(modelFormulas)){
  
  cformula <- modelFormulas[i]
  criterion <- strsplit(cformula, ' ~ ')[[1]][1]
  cmod <- glm(as.formula(cformula), data = data, family = 'binomial')
  cres <- summarize(cmod)[2, ]
  
  cres$category <- criterion
  
  if(i == 1){names(res.crime.categories) <- names(cres)}
  res.crime.categories[i, ] <- cres
}


# prepare estimates for plot
res.crime.categories$term <- factor(res.crime.categories$term, levels = c("OP.z", "CO.z", "AG.z", "EX.z", "EM.z", "HH.z"), 
                                    labels = c('Openness to Experience', 'Conscientiousness', 'Agreeableness vs. Anger', 'Extraversion', 'Emotionality', 'Honesty-Humility'))
res.crime.categories$category <- factor(res.crime.categories$category)
res.crime.categories$label <- ""
res.crime.categories$iccs <- substr(res.crime.categories$category, start = 15, stop = 178)
res.crime.categories$iccs <- factor(res.crime.categories$iccs, levels = c("1234", "05", "07", "08", "09"), 
                                    labels = c("Interpersonal crimes", "Property crimes", "Fraud, deception, corruption", 
                                    "Acts against public order, authority, \nand provisions of the state", "Acts against public safety \nand state security"))




# one hexaco trait + age + gender -----------------------------------------

modelFormulas <- as.vector(outer(sCrimeCategories, paste0(sHEXACOtraits.z, c(' + AGE + GENDER')), paste, sep = ' ~ '))

res.crime.categories.age.gender <- as.data.frame(matrix(nrow = 1, ncol = 14))

for(i in 1:length(modelFormulas)){
  
  cformula <- modelFormulas[i]
  criterion <- strsplit(cformula, ' ~ ')[[1]][1]
  cmod <- glm(as.formula(cformula), data = data, family = 'binomial')
  cres <- summarize(cmod)[2, ]
  
  cres$category <- criterion
  
  if(i == 1){names(res.crime.categories.age.gender) <- names(cres)}
  res.crime.categories.age.gender[i, ] <- cres
}


# prepare estimates for plot
res.crime.categories.age.gender$term <- factor(res.crime.categories.age.gender$term, levels = c("OP.z", "CO.z", "AG.z", "EX.z", "EM.z", "HH.z"), 
                                    labels = c('Openness to Experience', 'Conscientiousness', 'Agreeableness vs. Anger', 'Extraversion', 'Emotionality', 'Honesty-Humility'))
res.crime.categories.age.gender$category <- factor(res.crime.categories.age.gender$category)
res.crime.categories.age.gender$label <- ""
res.crime.categories.age.gender$iccs <- substr(res.crime.categories.age.gender$category, start = 15, stop = 178)
res.crime.categories.age.gender$iccs <- factor(res.crime.categories.age.gender$iccs, levels = c("1234", "05", "07", "08", "09"), 
                                    labels = c("Interpersonal crimes", "Property crimes", "Fraud, deception, corruption", 
                                               "Acts against public order, authority, \nand provisions of the state", "Acts against public safety \nand state security"))



# figure ------------------------------------------------------------------

make_plot <- function(results){
  ggplot(results, aes(x = OR, y = term, color = iccs, group = iccs, label = label)) +
    theme_bw(base_size = 13) +
    theme(plot.title = element_text(hjust = 0.5, face = "bold")) +
    theme(axis.title = element_text(face = "bold"),
          axis.text.y = element_text(face = "bold")) +
    scale_color_viridis(discrete = TRUE, option = "plasma", begin = .1, end = .97) + 
    ylab("") +
    xlab("Odds Ratio") +
    scale_x_continuous(limits = c(0.55, 1.3), breaks = seq(0.6, 1.3, 0.1)) +
    geom_vline(xintercept = 1, color = "grey", linewidth = .5) +
    geom_point(position = position_dodge(.5)) +
    geom_pointrange(aes(xmin = results$`95% CI OR lower`, xmax = results$`95% CI OR upper`), position = position_dodge(.5)) +
    geom_text(hjust = 0, vjust = -1) +
    theme(legend.position = "right", text = element_text(size = 26)) +
    labs(color = "Category") +
    guides(color = guide_legend(reverse = TRUE), group = guide_legend(reverse = TRUE))
}

plot.hexaco.iccs <- make_plot(res.crime.categories)
plot.hexaco.iccs.age.gender <- make_plot(res.crime.categories.age.gender)

# combine plots
plot.combined <- ggarrange(plot.hexaco.iccs, plot.hexaco.iccs.age.gender, ncol = 2, nrow = 1,
                           labels = c('(A)', '(B)'), font.label = list(face = 'bold', size = 15), common.legend = T, legend = "right")



