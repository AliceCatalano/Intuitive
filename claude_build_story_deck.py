"""Small deck: what was tested and what the tests gave. No interpretation. Every figure comes from the MATLAB scripts."""
src = open('/home/acatalano/Desktop/Intuitive/claude_build_atlas_v3.py').read()
exec(src.split('# =====================================================================================\n# 0  OPENING')[0])   # same style helpers
CL = DS + 'Figures_IR_ClusterFirstLast_avgref/IR_ClusterFirstLast_exit_%s_avgref.png'

s = content('Overview', 'What was tested')
table(s, 0.6, 1.5, 12.1, [
    ['Group', 'Measure', 'Comparison', 'Test'],
    ['Experts, Task 2 (n = 10)', 'Beta modulation, Motor and Frontal', 'first 3 vs last 3 repetitions', 'Shapiro-Wilk, paired t or Wilcoxon, repeated-measures ANOVA'],
    ['Residents', 'Beta modulation, Motor and Frontal', 'first vs last repetition, per scenario', 'repeated-measures ANOVA (Scenario x Repetition)'],
    ['Residents (n = 21)', 'Power per channel and band', 'first vs last repetition', 'cluster permutation test'],
    ['Experts (n = 10)', 'Power per channel and band', 'first 3 vs last 3 repetitions', 'cluster permutation test'],
], colw=[2.5, 3.0, 2.8, 3.8], size=13, rowh=0.7)

s = content('Experts · beta modulation', 'First 3 vs last 3 repetitions',
            foot='claude_Report_ERDERS_figs.m (figure) · claude_Exp_BetaMod_first3last3.m (tests), 10 experts')
pic(s, DS + 'Figures_Report_ERDERS/IE_Beta_by_repetition.png', 0.3, 1.3, 7.3, 5.55)
table(s, 7.75, 1.45, 5.0, [
    ['', 'Motor', 'Frontal'],
    ['Mean first 3', '1.22', '1.86'],
    ['Mean last 3', '1.20', '1.69'],
    ['Shapiro-Wilk p', '0.038', '0.470'],
    ['Paired test p', '0.375 (Wilcoxon)', '0.108 (t)'],
    ['ANOVA first/last p', '0.806', '0.108'],
    ['ANOVA repetition p', '0.251', '0.859'],
    ['ANOVA interaction p', '0.359', '0.621'],
], colw=[2.0, 1.55, 1.45], size=12, rowh=0.42)
card(s, 7.75, 5.1, 5.0, 1.65, 'ANOVA first/last x region', ['first/last p = 0.140', 'region p = 0.0003', 'interaction p = 0.335'], size=12)

s = content('Residents · beta modulation', 'First vs last repetition, per scenario',
            foot='claude_Res_Modulation_FirstLast_plot.m, sections 13 and 14')
pic(s, FL + 'IR_modulation_avgref_rmANOVA_Beta.png', 0.3, 1.3, 9.4, 5.55)
card(s, 9.85, 1.4, 2.9, 5.35, 'ANOVA, n = 19', [
    'Repetition: Frontal p = 0.044 (Holm 0.18), Motor p = 0.57',
    'Scenario: Frontal p = 0.007 (Holm 0.028)',
    'Interaction: not significant',
    'Mixed model: scenario Frontal p = 0.0007 (Holm 0.003), first/last not significant'], size=13)

s = content('Residents · power at needle exit', 'Cluster test, first vs last repetition',
            foot='Task_Res_ClusterFirstLast.m · -2..0 s before exit, black dots = significant cluster')
pic(s, CL % 'Theta', 0.4, 1.35, 6.2, 4.4)
pic(s, CL % 'Alpha', 6.75, 1.35, 6.2, 4.4)
card(s, 0.6, 5.85, 5.95, 1.0, None, ['Theta: decrease, 21 channels, p = 0.001'], size=13)
card(s, 6.75, 5.85, 5.98, 1.0, None, ['Alpha: decrease, Fp1, Fp2, F3, Fz, F4, p = 0.009'], size=13)

s = content('Experts · power at needle exit', 'Cluster test, first 3 vs last 3 repetitions',
            foot='Task_Exp_ClusterFirstLast.m · -2..0 s before exit, black dots = significant cluster')
pic(s, DS + 'Figures_Exp_ClusterFirstLast/Exp_exitERS_Theta_N3.png', 0.4, 1.35, 8.6, 5.45)
card(s, 9.2, 1.45, 3.55, 5.3, 'Result', ['Theta: decrease, Fz, F4, FC2, C4, p = 0.019'], size=14)

s = content('Cluster tests', 'All bands and both epochs')
table(s, 0.6, 1.5, 12.1, [
    ['Epoch · band', 'Residents, first vs last', 'Experts, first 3 vs last 3', 'Experts, first vs last'],
    ['Grasp · theta, alpha, beta, gamma', 'no cluster', 'no cluster', 'no cluster'],
    ['Exit · theta', 'decrease, p = 0.001', 'decrease, p = 0.019', 'no cluster'],
    ['Exit · alpha', 'decrease, p = 0.009', 'no cluster', 'no cluster'],
    ['Exit · beta', 'no cluster', 'no cluster', 'no cluster'],
    ['Exit · gamma', 'no cluster', 'no cluster', 'no cluster'],
], colw=[3.7, 2.8, 2.8, 2.8], size=14, rowh=0.55)

prs.save(ROOT + 'EEG_story_deck.pptx')
print('saved', len(prs.slides._sldIdLst))
