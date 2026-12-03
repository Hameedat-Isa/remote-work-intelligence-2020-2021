"""Week 7 Track A. Run: python data_preparation.py [raw_folder] [output_folder]."""
from pathlib import Path
import sys, re
import pandas as pd

root = Path(__file__).resolve().parent.parent
raw = Path(sys.argv[1]) if len(sys.argv)>1 else root/'01_Raw_Data'
out = Path(sys.argv[2]) if len(sys.argv)>2 else root/'03_Cleaned_Data'
out.mkdir(parents=True, exist_ok=True)
industry = {x: x+' Services' for x in ['Accommodation and Food','Administrative and Support','Arts and Recreation','Electricity, Gas, Water and Waste','Financial and Insurance','Professional, Scientific and Technical','Rental, Hiring and Real Estate']}
occ = {'Clerical and administrative workers':'Clerical and administrative','Community and personal service workers':'Community and personal service','Sales workers':'Sales','Technicians and trades workers':'Technicians and trades'}
quality=[]; mapping=[]; respondents=[]; patterns=[]; experiences=[]; hours=[]; barriers=[]; changes=[]; aspects=[]; policies=[]; issues=[]

def timecat(x):
    if pd.isna(x): return None
    if x.startswith('Rarely or never'): return 'Rarely or never'
    if x.startswith('I would'): return 'No remote work'
    if x.startswith('Less than 10%'): return 'Less than 10%'
    m=re.match(r'^(\d+)%',x)
    if not m: raise ValueError(x)
    return m.group(1)+'%'

def order(x):
    if pd.isna(x): return None
    if x in ['Rarely or never','No remote work']: return 0
    if x=='Less than 10%': return 1
    return int(x.rstrip('%'))//10+1

def record(y,d,i,field):
    mapping.append({'SurveyYear':y,'CSVColumnNumber':i+1,'Field':field,'OriginalQuestion':d.columns[i]})

def addlong(target, key, s, **kw):
    f=pd.DataFrame({'RespondentKey':key,'Answer':s})
    for k,v in kw.items(): f[k]=v
    target.append(f)

for y in [2020,2021]:
    d=pd.read_csv(raw/f'{y}_rws.csv')
    assert d.shape == ((1507,73) if y==2020 else (1512,109))
    assert not d.iloc[:,0].isna().any() and not d.iloc[:,0].duplicated().any() and not d.duplicated().any()
    for i,c in enumerate(d.columns):
        s=d.iloc[:,i]
        quality.append({'SurveyYear':y,'ColumnNumber':i+1,'Question':c,'DataType':str(s.dtype),'Missing':int(s.isna().sum()),'MissingPercent':100*s.isna().mean(),'DistinctNonBlank':s.nunique(),'Rows':len(d)})
        if s.dtype=='object': d.iloc[:,i]=s.str.strip().str.replace(r'\s+',' ',regex=True).replace('',pd.NA)
    col=lambda i: d.iloc[:,i]
    key=str(y)+'-'+col(0).astype(str)
    r=pd.DataFrame({'RespondentKey':key,'SurveyYear':y,'ResponseID':col(0)})
    fields={'Industry':3,'Occupation':5,'OrganisationSize':7,'Region':11,'ActualRecent':20,'PreferredRecent':27,'FuturePreference':28,'ProductivityRaw':32} if y==2020 else {'Industry':4,'Occupation':5,'OrganisationSize':6,'Region':8,'ActualRecent':11,'PreferredRecent':12,'FuturePreference':13,'ProductivityRaw':107}
    for field,i in fields.items(): r[field]=col(i); record(y,d,i,field)
    if y==2021:
        r.Industry=r.Industry.replace(industry)
        r.Occupation=r.Occupation.str.split(' - ',n=1).str[0].replace(occ)
    r.OrganisationSize=r.OrganisationSize.replace({'I am the only employee':'Single employee / sole operator','I am a sole trader/owner-operator':'Single employee / sole operator'})
    r['RecentPeriod']='Last 3 months (2020 survey)' if y==2020 else 'This year (2021 survey)'
    for field in ['ActualRecent','PreferredRecent','FuturePreference']:
        r[field]=r[field].map(timecat)
        r[field+'Order']=r[field].map(order)
    r['Participation']=r.ActualRecent.map(lambda x: None if pd.isna(x) else 'Rarely or never' if x=='Rarely or never' else 'Reported remote work')
    r['PreferenceGap']= [None if pd.isna(a) or pd.isna(p) else 'More' if p>a else 'Less' if p<a else 'Same category' for a,p in zip(r.ActualRecentOrder,r.PreferredRecentOrder)]
    r['Productivity']=r.ProductivityRaw.map(lambda x: None if pd.isna(x) else 'More productive' if 'more productive' in x else 'Less productive' if 'less productive' in x else 'About the same')
    respondents.append(r)
    pairs=[(12,'Reported','Last year (2019)'),(19,'Preferred','Last year (2019)'),(20,'Reported',r.RecentPeriod.iloc[0]),(27,'Preferred',r.RecentPeriod.iloc[0]),(28,'Future preferred','Future without COVID-19')] if y==2020 else [(9,'Reported','October–December 2020'),(10,'Preferred','October–December 2020'),(11,'Reported',r.RecentPeriod.iloc[0]),(12,'Preferred',r.RecentPeriod.iloc[0]),(13,'Future preferred','Future without COVID-19')]
    for i,metric,period in pairs:
        record(y,d,i,'WorkPatterns: '+metric+' / '+period)
        s=col(i).map(timecat)
        f=pd.DataFrame({'RespondentKey':key,'Metric':metric,'Period':period,'Answer':s,'CategoryOrder':s.map(order)})
        patterns.append(f)
    eitems=['Encouragement','Preparedness','Remote work common','Permission','Collaboration']
    for base,period in ([(13,'Last year (2019)'),(21,'Last 3 months (2020 survey)')] if y==2020 else [(25,'Last 6 months (2021 survey)')]):
        for k,item in enumerate(eitems+(['Recommend remote work'] if y==2020 else ['Promotion concerns','Regular breaks'])):
            i=base+k; record(y,d,i,'Experience: '+item); addlong(experiences,key,col(i),Item=item,Period=period)
    if y==2021:
        for i,item in [(93,'Feel better remotely'),(94,'More active remotely'),(95,'Feel better seeing colleagues')]:
            record(y,d,i,'Experience: '+item); addlong(experiences,key,col(i),Item=item,Period='2021 survey (no explicit period)')
    # One activity per respondent and work mode; paired averages only use valid values in both modes.
    act=[('Preparing and commuting',33,37),('Working',34,38),('Personal and family time',35,39),('Caring and domestic responsibilities',36,40)] if y==2020 else [('Preparing and commuting',37,42),('Working',38,43),('Personal and family time',40,45),('Caring and domestic responsibilities',39,44),('Sleep',41,46)]
    for item,wi,ri in act:
        w,rr=pd.to_numeric(col(wi),errors='coerce'),pd.to_numeric(col(ri),errors='coerce')
        ok=w.between(0,24)&rr.between(0,24)
        for i,mode,s in [(wi,'Workplace',w),(ri,'Remote',rr)]:
            record(y,d,i,'TimeAllocation: '+item+' / '+mode)
            invalid=s.notna()&~s.between(0,24)
            if invalid.any(): issues.append({'SurveyYear':y,'ColumnNumber':i+1,'Issue':'Hours outside 0–24; set to blank','Affected':int(invalid.sum())})
            hours.append(pd.DataFrame({'RespondentKey':key,'Activity':item,'WorkMode':mode,'Hours':s.where(s.between(0,24)),'PairValid':ok.astype(int)}))
    if y==2021:
        for start in [37,42]:
            t=d.iloc[:,start:start+5].dropna().sum(axis=1)
            issues.append({'SurveyYear':y,'ColumnNumber':start+1,'Issue':'Complete day total differs from 24 by more than 0.01 hours; retained (rounding/response discrepancy)','Affected':int((abs(t-24)>0.01000001).sum())})
    if y==2020:
        # Best/worst choices: count opportunity, not raw selections; one row per offered category.
        for start,end,target,group in [(41,61,barriers,'Barrier'),(61,73,aspects,'Aspect')]:
            for i in range(start,end,2):
                pair=[i,i+1]
                opts=[re.sub(r'\s+', ' ', x.strip()) for x in d.columns[i].split(' - ')[-1].split(';')]
                options=list(dict.fromkeys(opts))
                if len(options)!=len(opts): issues.append({'SurveyYear':y,'ColumnNumber':i+1,'Issue':'Repeated option in paired headers; count category once per opportunity','Affected':len(d)})
                mismatch=any(not set(col(j).dropna()).issubset(set(options)) for j in pair)
                if mismatch:
                    issues.append({'SurveyYear':y,'ColumnNumber':i+1,'Issue':'Response options mismatch; exclude both columns of pair from rankings','Affected':len(d)})
                    continue
                for j,kind in zip(pair, ['Most','Least'] if group=='Barrier' else ['Best','Worst']):
                    record(y,d,j,group+'Choices: '+kind)
                    for option in options:
                        valid=col(j).notna()
                        target.append(pd.DataFrame({'RespondentKey':key[valid],group:option,'ChoiceType':kind,'QuestionNumber':j+1,'Selected':col(j)[valid].eq(option).astype(int)}))
    else:
        for i in range(49,65):
            item=d.columns[i].split(' - ')[-1].strip(); record(y,d,i,'BarrierChange: '+item); addlong(changes,key,col(i),Barrier=item)
        for i,item in [(14,'Policy updated'),(15,'Split-day hybrid experience'),(16,'Actual split-day frequency'),(17,'Preferred split-day frequency'),(18,'Required workplace attendance'),(19,'Required workplace time'),(20,'Policy suits me'),(21,'Choose amount of remote work'),(22,'Choose remote days'),(23,'Manager discretion'),(24,'Policy sentiment'),(32,'Perceived employer benefit')]:
            record(y,d,i,'Policies: '+item); s=col(i).map(timecat) if i in [16,17,19] else col(i); addlong(policies,key,s,Item=item)

outputs={'Respondents':respondents,'WorkPatterns':patterns,'Experience':experiences,'TimeAllocation':hours,'BarrierChoices':barriers,'BarrierChange':changes,'AspectChoices':aspects,'Policies':policies}
for name,parts in outputs.items():
    df=pd.concat(parts,ignore_index=True)
    df.to_csv(out/f'{name}.csv',index=False)
    print(name,len(df))
r=pd.concat(respondents,ignore_index=True)
assert len(r)==3019 and r.RespondentKey.is_unique
for name,parts in outputs.items():
    if name!='Respondents': assert set(pd.concat(parts).RespondentKey).issubset(set(r.RespondentKey))
for name,rows in [('DataQuality',quality),('QuestionMapping',mapping),('CleaningIssues',issues)]: pd.DataFrame(rows).to_csv(out/f'{name}.csv',index=False)
print('Complete. Data saved to',out)
