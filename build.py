"""Build display tables and figures; optional document rendering via --documents. Python 3."""
from pathlib import Path
import re, json, csv
import pandas as pd, numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
R=Path(__file__).resolve().parent; I=R/'inputs'; F=R/'figures';F.mkdir(exist_ok=True)
def read(n):return pd.read_csv(I/(n+'.csv'))
H=read('table_historical').set_index('item'); A=read('figure_annual_data'); P=read('paired_summary'); G=read('gallup_reconciled'); D=read('design_audit'); C=read('REVISED_PERCENTAGE_REGISTER'); FS=read('fixed_support')
labels={'happy':'Very or somewhat happy','very_happy':'Very happy','not_at_all_happy':'Not at all happy','fear_demonstration':'Fear of demonstrations','fear_voting':'Fear of voting','fear_public_office':'Fear of running for office','frequent_fear':'Frequent personal/family fear','fear_travel':'Fear of travel','low_local_influence':'Little/no local influence','unsafe_public_expression':'Unsafe public expression (retrospective)','family_victimization':'Respondent/family victimization','wrong_direction':'Wrong national direction','finances_worse':'Worsening household finances','jobs_worse':'Worsening employment prospects','would_emigrate':'Willingness to emigrate'}
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.labelsize':10,'xtick.labelsize':9,'ytick.labelsize':9,'legend.fontsize':9,'pdf.fonttype':42,'svg.fonttype':'none'})
blue='#214c73'; ochre='#b07132'; gray='#787878'
def save(fig,n):
 for ext in ['png','pdf','svg']:fig.savefig(F/f'{n}.{ext}',dpi=320,bbox_inches='tight',pad_inches=.08)
 plt.close(fig)
import sys
from critique_check.equal_odds import calculate as calculate_equal_odds
calculate_equal_odds()
if "--reuse-figures" not in sys.argv:
 import figures  # builds all six main and four supplementary figures
# CSV display values; retain full precision input in package.
def pp(x):return f'{100*x:+.2f}'.replace('-','−')
def ci(x,l,h):return f'{pp(x)} [{pp(l)}, {pp(h)}]'
def pct(x):return f'{100*x:.2f}'
def table_spec(name):
 if name in ['postreview_holm','postreview_period','nonresponse','reporting_bias']:
  lab={'demonstration':'Demonstrations','voting':'Voting','public_office':'Public office'}; order=['demonstration','voting','public_office']; MR=R/'measurement_robustness'
  if name=='postreview_holm':
   z=pd.read_csv(MR/'multiplicity_counts.csv');ml={'rd':'Percentage points','log_or':'Log odds ratio','log_pr':'Log prevalence ratio','cohen_h':'Cohen’s h'};rows=[[ml[r.metric],f'{r.civic_holm20}/3',f'{r.civic_holm48}/3',f'{r.finance_holm20}/1',f'{r.economic_holm48}/2'] for r in z.itertuples()];rows.append(['Total',f'{z.civic_holm20.sum()}/12',f'{z.civic_holm48.sum()}/12',f'{z.finance_holm20.sum()}/4',f'{z.economic_holm48.sum()}/8'])
   return ('Table 4. Conditional multiplicity diagnostics by metric and family',['Metric','Civic: Holm20','Civic: Holm48','Finance: Holm20','Finance + jobs: Holm48'],rows,[1.55,1.05,1.05,1.12,1.48],'Numerators count positive civic or negative economic paired contrasts with conditional Holm-adjusted p < 0.05; denominators count tested contrasts. Holm20 includes finance but not jobs; Holm48 includes both. Correlated transformations are not independent findings; no verified design-based familywise control.')
  if name=='postreview_period':
   z=read('paired_threshold_period').query('threshold=="unhappy" and metric=="rd" and start in [2014,2015]');rows=[]
   for item in order:
    q=z[z.item.eq(item)].set_index('start');r=q.loc[2014];a=q.loc[2015];rows.append([lab[item],ci(r.estimate,r.lo,r.hi),ci(a.estimate,a.lo,a.hi)])
   return ('Table 5. Paired percentage-point excesses including and excluding 2014',['Activity','2014–2019','2015–2019'],rows,[1.65,2.30,2.30],'Equal-wave estimates and province-block sensitivity intervals (pp). Joint-valid responses; neither period has verified original design variance. Values are existing period-restriction results, not new estimates.')
  if name=='nonresponse':
   z=pd.read_csv(MR/'nonresponse_summary.csv').set_index('item');rows=[]
   for item in order:
    r=z.loc[item];rows.append([lab[item],pp(r.joint_valid_estimate),f'{pp(r.lower)} to {pp(r.upper)}',pp(r.minimum_annual_lower),f'{int(r.positive_annual_lower)}/6'])
   return ('Table S10. Sharp bounds under unrestricted missing-item completion',['Activity','Joint-valid excess (pp)','Completed-frame bounds (pp)','Minimum annual lower (pp)','Positive annual lower'],rows,[1.48,1.03,1.57,1.14,1.03],'Equal-wave bounds over the fixed positive-weight interview frame; recorded valid answers held fixed. Not sampling confidence intervals. The joint-valid estimate describes a different response population.')
  z=pd.read_csv(MR/'reporting_bias_tipping.csv').set_index('item');rows=[]
  for item in order:
   r=z.loc[item];rows.append([lab[item],pp(r.estimate),pp(r.net_bias_to_zero),pp(r.net_bias_to_shift_lower_to_zero),pp(r.balanced_per_cell_shift_to_zero)])
  return ('Table S11. Hypothetical reporting-bias tipping points',['Activity','Observed excess (pp)','Net bias to zero (pp)','Net bias to shift lower to zero (pp)','Balanced per-cell shift to zero (pp)'],rows,[1.36,1.04,1.05,1.40,1.40],'Net bias is differential across sex and outcome; a positive bias is subtracted. The lower-endpoint shift assumes unchanged province-deletion dispersion. Per-cell construction is a feasible uniform bound on four opposed prevalence shifts, not an estimated misclassification rate.')
 if name=='report_sources':
  q=pd.read_csv(R/'questionnaire_audit.csv')
  return ('Table S9. Primary annual survey reports',['Year','English questionnaire','Report (hyperlinked)'],[[str(r.year),f'{r.happiness_question}; {r.civic_fear_question}',r.source_url] for r in q.itertuples()],[.55,1.35,4.35],'Source: Asia Foundation annual reports. The translated field instruments have not been independently verified.')
 if name=='sample':
  rows=[[str(int(r.year)),f'{r.archive_n:,}',f'{r.selected_n:,}',f'{r.excluded_n:,}',r.selected_weight] for r in D.itertuples()];rows.append(['Total','74,351','68,200','6,151','—'])
  return ('Table 1. Historical sample selection and archived weights',['Wave','Archived','Retained','Excluded','Selected weight'],rows,[.65,.85,.85,.85,3.1],'Positive no-intercept weights define the primary sample. All excluded interviews are male. The 2015 PSU is missing; M5 is a proxy. See Supplement S1.')
 if name=='historical':
  z=read('province_all');rows=[]
  for item,r in H.iterrows():
   q=z[z.item.eq(item)].set_index('mode');a=q.loc['raw'];b=q.loc['standardized']
   def both(v,l,h,p):return f'{pp(v)}\nA [{pp(l)}, {pp(h)}]\nP [{pp(p.lo)}, {pp(p.hi)}]'
   rows.append([labels[item],str(int(r.waves)),pct(r.male),pct(r.female),both(r.gap,r.lo,r.hi,a),both(r.std_gap,r.std_lo,r.std_hi,b)])
  return ('Table 2. Historical sex-specific proportions and gender contrasts',['Outcome','k','Men %','Women %','Raw gap / intervals','Std. gap / intervals'],rows,[1.58,.35,.55,.57,1.63,1.62],'Equal-wave estimates, valid responses; k = waves. Gaps and intervals in percentage points, female minus male. A = approximate archived-cluster 95% interval; P = province-block sensitivity interval (t(33)); neither recovers verified survey-design uncertainty. Standardized for age, residence, marital status and broad education. No simultaneous coverage. Financial change, jobs and migration cover 2015–2019.')
 if name=='metrics':
  z=read('paired_metrics'); labs={'demonstration':'Demonstration fear','voting':'Voting fear','public_office':'Fear of running for office','personal_fear':'Personal/family fear','financial_decline':'Financial deterioration'}; rows=[]
  for item,lab in labs.items():
   q=z[z.item.eq(item)].set_index('metric');row=[lab]
   for metric in ['rd','log_or','log_pr','cohen_h']:
    r=q.loc[metric];f=100 if metric=='rd' else 1;d=2 if metric=='rd' else 3
    row.append(f'{r.estimate*f:+.{d}f} [{r.lo*f:+.{d}f}, {r.hi*f:+.{d}f}]'.replace('-','−'))
   rows.append(row)
  return ('Table 3. Paired cross-metric contrasts',['Outcome','Difference (pp)','Difference in log OR','Difference in log PR','Difference in h'],rows,[1.34,1.22,1.22,1.22,1.25],'Each cell gives the equal-wave difference in the contextual outcome gender gap minus the unhappiness gender gap, followed by the province-block sensitivity interval. Same joint-valid records; finance covers 2015–2019. OR = odds ratio; PR = prevalence ratio; h = Cohen’s h. Intervals not simultaneous.')
 if name=='province':
  z=read('province_all');rows=[]
  for item,r in H.iterrows():
   q=z[z.item.eq(item)].set_index('mode');a=q.loc['raw'];b=q.loc['standardized'];rows.append([labels[item],ci(r.gap,r.lo,r.hi),ci(a.estimate,a.lo,a.hi),ci(r.std_gap,r.std_lo,r.std_hi),ci(b.estimate,b.lo,b.hi)])
  return ('Table S1. Selected historical contrasts under both uncertainty conventions',['Outcome','Raw: archive','Raw: province','Std.: archive','Std.: province'],rows,[1.65,1.15,1.15,1.15,1.15],'All estimates and intervals in percentage points, female minus male endorsement of named item. Archive = approximate 95% archived-cluster interval. Province = t(33) delete-one-province sensitivity interval. Neither is a recovered original sampling design.')
 if name=='paired':
  lab={'demonstration':'Demonstration fear','voting':'Voting fear','public_office':'Fear of running for office','personal_fear':'Frequent personal/family fear','financial_decline':'Financial deterioration'}
  rows=[[lab[r.item],str(int(r.waves)),pp(r.difference),f'{pp(r.lo)} to {pp(r.hi)}',f'{pp(r.min_annual)} to {pp(r.max_annual)}'] for r in P.itertuples()]
  return ('Table 3. Paired difference in gender gaps: contextual outcome minus unhappiness',['Outcome','k','Difference (pp)','Province-block interval (pp)','Annual range (pp)'],rows,[1.75,.48,.95,1.65,1.47],'Same valid-response population for both outcomes; k = number of waves. Province-block intervals are heuristic sensitivity intervals, not verified complex-survey confidence intervals.')
 if name=='contemporary':
  rows=[]
  for ix in [0,1,2,3,4,5,6]:
   r=C.iloc[ix];rows.append([r['source'].replace('UN Women 2025 Flagship','UN Women 2025').replace('UN Women 2026 monitoring','UN Women 2026'),r['item'].replace(' (sum published categories)',''),f'{float(r.women_pct):.1f}',f'{float(r.men_pct):.1f}',f'{float(r.women_minus_men_pp):+.1f}'.replace('-','−')])
  return ('Table S2. Selected contemporary reported sample contrasts',['Survey','Outcome','Women %','Men %','Gap (pp)'],rows,[1.05,3.1,.75,.70,.70],'UNFPA 2024 fieldwork 2023–2024; UN Women 2025 face-to-face and 2026 telephone surveys are distinct populations. See references [8,9] and Supplement S3. Outcomes and denominators are not interchangeable. No design-adjusted intervals available.')
 if name=='base_rate':
  z=pd.read_csv(R/'critique_check/paired_equal_odds.csv');rows=[]
  for item in ['fear_demonstration','fear_voting','fear_public_office']:
   q=z[z.item.eq(item)];a=q.actual_gap.mean();b=q.expected_equal_pr_gap.mean();c=q.expected_equal_or_gap.mean();rows.append([labels[item],pp(a),pp(b),pp(c),f'{100*b/a:.1f}'])
  return ('Table S3. Equal-relative-effect benchmarks for political-fear gaps',['Item','Observed gap (pp)','Equal-PR gap (pp)','Equal-OR gap (pp)','PR benchmark / observed (%)'],rows,[1.82,1.02,1.02,1.02,1.39],'Equal-wave averages of same-response-population gaps. PR = prevalence ratio; OR = odds ratio. The last column is a descriptive ratio of two quantities, not the percentage of the gap caused by base rates.')
 if name in ['all_context','holm48']:
  z=pd.read_csv(R/'critique_check/all_context_paired.csv');rows=[];order=['fear_demonstration','fear_voting','fear_public_office','frequent_fear','fear_travel','low_local_influence','wrong_direction','family_victimization','unsafe_public_expression','finances_worse','jobs_worse','would_emigrate']; short={'unsafe_public_expression':'Unsafe public expression','family_victimization':'Respondent/family victimization','would_emigrate':'Willingness to emigrate*','fear_public_office':'Running for public office','frequent_fear':'Personal/family fear','low_local_influence':'Little/no local influence','jobs_worse':'Worsening job prospects','finances_worse':'Worsening finances'}
  for item in order:
   q=z[z.item.eq(item)].set_index('metric');row=[short.get(item,labels[item])]
   for metric in ['rd','log_or','log_pr','cohen_h']:
    r=q.loc[metric];f=100 if metric=='rd' else 1;d=2 if metric=='rd' else 3
    if name=='all_context':row.append(f'{r.estimate*f:+.{d}f}\n[{r.lo*f:+.{d}f}, {r.hi*f:+.{d}f}]'.replace('-','−'))
    else:row.append(f'{r.holm_all48:.6f}' if r.holm_all48<.001 else f'{r.holm_all48:.4f}')
   rows.append(row)
  if name=='all_context':return ('Table S4. Complete paired comparison across selected contextual outcomes',['Context','Difference (pp)','Log OR difference','Log PR difference','h difference'],rows,[1.6,1.17,1.17,1.17,1.16],'Estimate and province-block sensitivity interval, conditional on the deletion procedure and t(33) reference. Unhappiness gap subtracted from the context gap within each joint-valid population. Financial change, jobs and emigration: 2015–2019; others: 2014–2019. *Emigration is a preference, not necessarily adverse.')
  return ('Table S5. Broader Holm adjustment across 48 paired tests',['Context','pp','Log OR','Log PR','h'],rows,[2.25,1.0,1.0,1.0,1.0],'Adjusted two-sided conditional p-values, not verified survey-design p-values. The family contains the 12 contexts in Table S4 × four metrics, not all analyses undertaken. *Emigration is a preference.')
 if name=='fixed_annual':
  rows=[]
  for r in FS.itertuples():rows.append([str(r.year),pct(r.retained_weight),pp(r.raw_supported),pp(r.demographic_standardized),pp(r.education_standardized),pp(r.education_increment)])
  return ('Table S6. Annual fixed-support composition comparison',['Year','Weight retained (%)','Supported raw','Demographic','+ Education','Education increment'],rows,[.55,1.0,1.05,1.17,1.17,1.25],'Gaps and increment in pp, female minus male happiness. Within each wave the last four columns use identical supported records. Increment = education-standardized minus demographic-standardized; not a causal effect. Annual point estimates, not equivalence tests.')
 if name=='denominators':
  z=pd.read_csv(R/'critique_check/happiness_denominators.csv');rows=[]
  for r in z.itertuples():rows.append([str(r.year),pp(r.gap_valid),pp(r.gap_all)])
  for start in [2014,2018]:
   q=z[z.year.ge(start)];rows.append([f'{start}–2019 average',pp(q.gap_valid.mean()),pp(q.gap_all.mean())])
  rows.append(['2021 (published)','—','−2.80*'])
  return ('Table S7. Historical happiness gaps under alternative denominators',['Period','Valid-response gap (pp)','All-positive-weight gap (pp)'],rows,[2.05,2.1,2.1],'*The 2021 entry is the published rounded sex gap, not a reconstruction; its exact denominator is unverified. Earlier all-response proportions include non-valid answers in the denominator, not as happy responses. Missing answers are not counted as unhappy in the main analysis.')
 if name=='period_sensitivity':
  z=pd.read_csv(R/'critique_check/happiness_period_province.csv');rows=[]
  for r in z.itertuples():
   a=str(r.start);lab=f'{a}–2019 average' if a.isdigit() and a!='2019' else ('2019' if a=='2019' else a.replace('change_','').replace('_',' to ')+' change');rows.append([lab,pp(r.estimate),f'{pp(r.lo)} to {pp(r.hi)}'])
  return ('Table S8. Historical period and endpoint sensitivity of the happiness gap',['Period or endpoint change','Estimate (pp)','Province-block interval (pp)'],rows,[2.3,1.2,2.75],'Equal-wave average gaps or last minus first annual gap. Positive change indicates movement of the signed female-minus-male happiness gap in the positive direction. Conditional province-block intervals, not a verified trend test.')
 raise KeyError(name)
fig_captions={
'annual':('Figure 1. Historical proportions by sex and year.','General happiness combines very and somewhat happy; civic fear combines some and a lot of fear. All panels use 0–100%; item-specific valid denominators. SAP archived weights.'),
'annual_gaps':('Figure 2. Annual differences in unhappiness and reported fear.','Female minus male in percentage points. Unhappiness is not very/not at all happy; frequent personal/family fear is always/often. Blue intervals are approximate archived-cluster intervals; grey intervals are province-block sensitivity intervals. Neither reconstructs the original design.'),
'fixed':('Figure 3. Fixed-support composition comparison.','Province-block sensitivity intervals. The final three estimates use identical supported records; the education increment is evaluated as a paired change, not the difference between independent intervals. Not a causal effect.'),
'forest':('Figure 4. Contrasts for the selected historical outcomes.','Fifteen selected outcomes shown, including all three political-participation fear questions. Positive gaps indicate more female endorsement of the specified adverse response, except willingness to emigrate (*), a preference without a welfare orientation. Happiness complements reverse Table 2 signs. Blue: archived-cluster interval; grey: province-block sensitivity interval. Financial change, jobs and migration cover 2015–2019. No common welfare scale.'),
'paired':('Figure 5. Annual and period-average paired gender-gap contrasts.','Contextual adverse response minus unhappiness gender gap, on identical valid-response populations. Blue: approximate archived-cluster intervals; grey: annual province-block sensitivity intervals; ochre diamonds: equal-wave averages and across-wave province-block intervals. Financial change covers 2015–2019. No simultaneous coverage.'),
'gallup':('Figure 6. Published Gallup current and future life evaluations.','A–B: full ladder scale; 2018–2019 pooled point at midpoint, 2021 straddles transition. C: female-minus-male gap point estimates; no annual gap intervals. D: 2022 change in gap from 2018–2019, with nominal 95% intervals from published interaction SEs (not design- or multiplicity-adjusted). Stutzman et al. [7], Table S5; open markers: 2023 current-life estimates from WHR 2026 [12], note 13. No synthetic observations.'),
'bounds':('Figure S1. Identification regions for continuous symptom/stressor mean gaps.','Unrestricted within-bin scores, sex-specific unimodality and common within-bin mean scenarios. Female minus male; score points on distinct instruments. Bounds conditional on printed masses, not confidence intervals. Shape and common-mean restrictions are not verified.'),
'coverage':('Figure S2. Hypothetical effective-coverage sensitivity.','Lines: unrestricted prevalence among uncovered people; dots: reported sample gaps. The coverage scenarios are not estimates of telephone recontact coverage. *Mental-health comparison assumes comparable recall periods and uses 45%, the upper endpoint of the reported approximate 44–45% male locality-specific range (UN Women [9], p. 16, note 32), not a pooled male prevalence; recall comparability and effective coverage remain unverified.'),
'evidence_map':('Figure S3. Instrument and fieldwork map.','Distinct survey populations: SAP probability-sample subset; Gallup repeated cross-sections; Wani et al. selected six-province sample; UNFPA household sample (21 provinces); UN Women 2025 face-to-face ages 19–54 and 2026 mixed returning/new telephone respondents. Calendar marks indicate approximate survey years/periods, not an observed common series. No Gallup surveys in 2024–2025.'),
'gallup_sensitivity':('Figure S4. Multiplicity sensitivity of the current-life gender interaction.','Normal approximation using all rounded printed coefficients and SEs. Uniform hypothetical variance inflation applied within each family, not a reconstruction of actual survey effects. Dashed horizontal threshold is 0.05.')}

def doc_base():
 d=Document();s=d.sections[0];s.page_width=Inches(8.27);s.page_height=Inches(11.69);s.top_margin=Inches(.85);s.bottom_margin=Inches(.82);s.left_margin=Inches(.99);s.right_margin=Inches(.99);s.header_distance=Inches(.36);s.footer_distance=Inches(.38)
 sty=d.styles['Normal'];sty.font.name='Liberation Serif';sty.font.size=Pt(11);sty.paragraph_format.space_after=Pt(5);sty.paragraph_format.line_spacing=1.08;sty.paragraph_format.widow_control=True
 for sn,sz in [('Title',19),('Heading 1',15),('Heading 2',12)]:
  st=d.styles[sn];st.font.name='Liberation Sans';st.font.size=Pt(sz);st.font.color.rgb=RGBColor.from_string('202020');st.font.bold=True;st.paragraph_format.space_before=Pt(12 if sn!='Title' else 0);st.paragraph_format.space_after=Pt(5);st.paragraph_format.keep_with_next=True
 cap=d.styles['Caption'];cap.font.name='Liberation Sans';cap.font.size=Pt(9);cap.font.italic=False;cap.font.bold=False;cap.font.color.rgb=RGBColor.from_string('343B42');cap.paragraph_format.space_before=Pt(5);cap.paragraph_format.space_after=Pt(4)
 hp=s.header.paragraphs[0];hp.alignment=WD_ALIGN_PARAGRAPH.LEFT;r=hp.add_run('WALSH  •  AFGHANISTAN: HAPPINESS AND CIVIC FEAR');r.font.name='Liberation Sans';r.font.size=Pt(8);r.font.color.rgb=RGBColor.from_string('62717B')
 fp=s.footer.paragraphs[0];fp.alignment=WD_ALIGN_PARAGRAPH.RIGHT;r=fp.add_run('Working paper  |  ');r.font.name='Liberation Sans';r.font.size=Pt(8);r.font.color.rgb=RGBColor.from_string('62717B');fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');fp._p.append(fld)
 d.core_properties.author='Shannon L. Walsh';d.core_properties.title='Beyond Happiness: Gender Differences in Reported Happiness and Fear of Civic Participation in Afghanistan, 2014–2019, and the Limits of Cross-Survey Comparisons After 2021';d.core_properties.subject='Historical Afghan subjective well-being and civic fear';d.core_properties.keywords='Afghanistan; subjective well-being; gender differences; survey methodology; working paper';return d

def linked_run(p, url, label=None, size=None):
 h=OxmlElement('w:hyperlink');h.set(qn('r:id'),p.part.relate_to(url,RT.HYPERLINK,is_external=True))
 r=OxmlElement('w:r');pr=OxmlElement('w:rPr');col=OxmlElement('w:color');col.set(qn('w:val'),'214C73');pr.append(col);u=OxmlElement('w:u');u.set(qn('w:val'),'single');pr.append(u)
 if size is not None:
  sz=OxmlElement('w:sz');sz.set(qn('w:val'),str(round(size*2)));pr.append(sz)
 r.append(pr);t=OxmlElement('w:t');t.text=label or url;r.append(t);h.append(r);p._p.append(h)
def styled_para(d,text,style=None):
 p=d.add_paragraph(style=style)
 text=text.replace('`','')
 for i,x in enumerate(re.split(r'\*\*(.*?)\*\*',text)):
  for chunk in re.split(r'(https?://[^\s]+)',x):
   if not chunk:continue
   if chunk.startswith(('https://','http://')):
    url=chunk.rstrip('.,;');linked_run(p,url,size=9.5 if re.match(r'^\[\d+\]',text) else None)
    if len(chunk)>len(url):p.add_run(chunk[len(url):])
   else:r=p.add_run(chunk);r.bold=bool(i%2)
 return p

def add_table(d,name):
 title,heads,rows,widths,note=table_spec(name); p=d.add_paragraph(title,style='Caption');p.runs[0].bold=True;p.paragraph_format.keep_with_next=True
 t=d.add_table(rows=1,cols=len(heads));t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
 for i,width in enumerate(widths):t.columns[i].width=Inches(width)
 for vals,header in [(heads,True)]+[(r,False) for r in rows]:
  row=t.rows[0] if header else t.add_row();pr=row._tr.get_or_add_trPr();no=OxmlElement('w:cantSplit');pr.append(no)
  if header:repeat=OxmlElement('w:tblHeader');pr.append(repeat)
  for i,val in enumerate(vals):
   c=row.cells[i];c.width=Inches(widths[i]);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER;p=c.paragraphs[0];p.paragraph_format.space_after=Pt(1 if name=='historical' else 2.5);p.paragraph_format.space_before=Pt(1 if name=='historical' else 2.5);p.paragraph_format.line_spacing=1.0 if name=='historical' else 1.02
   if i>0 and (name in ['historical','paired','contemporary','metrics','province'] and i>=2 or name=='sample' and i in [1,2,3] or name in ['base_rate','all_context','holm48','fixed_annual','denominators','period_sensitivity','postreview_holm','postreview_period','nonresponse','reporting_bias']):p.alignment=WD_ALIGN_PARAGRAPH.RIGHT
   
   if name=='report_sources' and not header and i==2:linked_run(p,str(val),label='Asia Foundation annual report (PDF)',size=9)
   else:
    r=p.add_run(str(val));r.font.name='Liberation Sans';r.font.size=Pt(8.2 if name in ['historical','metrics','province','all_context'] else 9);r.bold=header
   if header:
    sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'E9EFF3');c._tc.get_or_add_tcPr().append(sh)
   elif len(t.rows)%2==1:
    sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'F5F7F8');c._tc.get_or_add_tcPr().append(sh)
  if header or vals==rows[-1] or name in ['sample','historical','metrics','contemporary','province','base_rate','all_context','holm48','fixed_annual','denominators','period_sensitivity','postreview_holm','postreview_period','nonresponse','reporting_bias']:
   for c in row.cells:
    for p in c.paragraphs:p.paragraph_format.keep_with_next=True
 p=d.add_paragraph(note,style='Caption');p.paragraph_format.space_after=Pt(9);p.paragraph_format.keep_together=True

def add_fig(d,name):
 p=d.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.keep_with_next=True;p.add_run().add_picture(str(F/f'{name}.png'),width=Inches(6.23))
 title,cap=fig_captions[name];p=d.add_paragraph(style='Caption');p.paragraph_format.keep_together=True;p.add_run(title+' ').bold=True;p.add_run(cap)

equations={
 'prevalence':['p̂(s,j,t) = Σ[i ∈ V(s,j,t)] w(i,t)Y(i,j) / Σ[i ∈ V(s,j,t)] w(i,t)     (1)'],
 'gap':['Ĝ(j) = (1/|T(j)|) Σ[t ∈ T(j)] [p̂(f,j,t) − p̂(m,j,t)]     (2)'],
 'standardized':['Ĝstd(j) = (1/|T(j)|) Σ[t ∈ T(j)] Σ[c ∈ C(j,t)]', 'q(j,t,c) [p̂(f,j,t,c) − p̂(m,j,t,c)]     (3)'],
 'paired':['D̂(A,k) = (1/|T(A)|) Σ[t ∈ T(A)] {gₖ[p̂*(f,A,t), p̂*(m,A,t)]','− gₖ[p̂*(f,U,t), p̂*(m,U,t)]}     (4)'],
 'bounds':['L(s,t) = Σ[i] w(i,t)[A⁻(i) − U⁺(i)] / W(s,t),     (S1a)','H(s,t) = Σ[i] w(i,t)[A⁺(i) − U⁻(i)] / W(s,t).     (S1b)'],
 'bias':['Dref(A,1) = D̂(A,1) − B̄.     (S2)']}
def add_equation(d,name):
 p=d.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.keep_together=True;p.paragraph_format.space_before=Pt(3);p.paragraph_format.space_after=Pt(5)
 for i,line in enumerate(equations[name]):
  if i:p.add_run().add_break()
  r=p.add_run(line);r.font.name='DejaVu Serif';r.font.size=Pt(10.3)

def render_doc(source,output):
 d=doc_base()
 if 'Supplementary' in source.name:
  d.sections[0].footer.paragraphs[0].runs[0].text='Working-paper supplement  |  '
  d.styles['Normal'].paragraph_format.line_spacing=1.05
  d.styles['Normal'].paragraph_format.space_after=Pt(4.5)
 for block in re.split(r'\n[ \t]*\n+',source.read_text().strip()):
  block=block.strip()
  if not block:continue
  if block.startswith('# '):d.add_paragraph(block[2:],style='Title')
  elif block.startswith('## '):
   h=d.add_heading(block[3:],level=1)
   if 'Supplementary' in source.name and block=='## References':h.paragraph_format.page_break_before=True
  elif block.startswith('### '):d.add_heading(block[4:],level=2)
  elif block.startswith('{{TABLE '):add_table(d,block[8:-2])
  elif block.startswith('{{EQ '):add_equation(d,block[5:-2])
  elif block.startswith('{{FIG '):add_fig(d,block[6:-2])
  elif block.startswith('Shannon L. Walsh | Independent Researcher | ORCID: https://orcid.org/'):
   p=d.add_paragraph();p.add_run('Shannon L. Walsh').bold=True;p.add_run(' | Independent Researcher | ');linked_run(p,'https://orcid.org/0009-0009-7755-0223',label='ORCID: 0009-0009-7755-0223');p.paragraph_format.space_after=Pt(3)
  else:
   p=styled_para(d,block.replace('\n',' '));
   if block.startswith('Shannon L. Walsh'):p.runs[0].bold=True;p.paragraph_format.space_after=Pt(3)
   if block.startswith(('Working paper |','Working-paper supplement |')):p.runs[0].italic=True;p.runs[0].font.size=Pt(9)
   if block.startswith('ORCID:'):p.paragraph_format.space_after=Pt(3)
   if re.match(r'^\[\d+\]',block):p.paragraph_format.left_indent=Inches(.18);p.paragraph_format.first_line_indent=Inches(-.18);p.paragraph_format.space_after=Pt(3);p.paragraph_format.line_spacing=1.04;[setattr(r.font,'size',Pt(9.5)) for r in p.runs]
 d.save(output)
# Export the main display tables for traceability independently of the DOCX.
for name in ['sample','historical','metrics','province','contemporary','base_rate','all_context','holm48','fixed_annual','denominators','period_sensitivity','report_sources','postreview_holm','postreview_period','nonresponse','reporting_bias']:
 _,h,r,_,_=table_spec(name)
 with (R/f'table_{name}_display.csv').open('w',newline='',encoding='utf-8') as f:w=csv.writer(f);w.writerow(h);w.writerows(r)
print('Built display tables and figures (or reused supplied figures).')
if '--documents' in sys.argv:
 for source, output in [('manuscript.md','Beyond_Happiness.docx'),('Supplementary_Methods.md','Beyond_Happiness_Supplement.docx')]:
  if not (R/source).is_file():raise SystemExit(f'Missing editorial source {source}; obtain it from the separate editorial archive.')
  render_doc(R/source,R/output)
 print('Built editable working-paper documents.')
