"""Reproducible survey summaries and independent source checks. Run from project root."""
from pathlib import Path
import pandas as pd
import numpy as np
ROOT=Path(__file__).resolve().parent.parent

def load(root=ROOT):
    return {p.stem:pd.read_csv(p) for p in (root/'03_Cleaned_Data').glob('*.csv')}

def summarize(t):
    r=t['Respondents']; yr=r.set_index('RespondentKey').SurveyYear
    def year(df): return df.assign(SurveyYear=df.RespondentKey.map(yr))
    def distribution(df, groups, answer):
        z=df.dropna(subset=[answer]).groupby(groups+[answer],dropna=False).size().rename('Count').reset_index()
        z['Denominator']=z.groupby(groups,dropna=False).Count.transform('sum'); z['Rate']=z.Count/z.Denominator; return z
    a={}
    a['Population']=r.groupby('SurveyYear').agg(Respondents=('RespondentKey','nunique'),ValidFuture=('FuturePreference','count')).reset_index()
    for c in ['Participation','PreferenceGap','Productivity','Industry','Occupation','FuturePreference']:
        a[c]=distribution(r,['SurveyYear'],c)
    for c in ['Industry','Region','OrganisationSize']:
        a['Preference by '+c]=distribution(r,['SurveyYear',c],'FuturePreference')
    a['WorkPatterns']=distribution(year(t['WorkPatterns']),['SurveyYear','Metric','Period'],'Answer')
    a['Experience']=distribution(year(t['Experience']),['SurveyYear','Period','Item'],'Answer')
    e=a['Experience']; g=e.groupby(['SurveyYear','Period','Item']).agg(Denominator=('Count','sum')).reset_index(); n=e[e.Answer.isin(['Strongly agree','Somewhat agree'])].groupby(['SurveyYear','Period','Item']).Count.sum().rename('Count').reset_index(); a['Agreement']=g.merge(n,how='left').fillna({'Count':0}); a['Agreement']['Rate']=a['Agreement'].Count/a['Agreement'].Denominator
    for table,col in [('BarrierChoices','Barrier'),('AspectChoices','Aspect')]:
        df=t[table]; a[table]=df.groupby([col,'ChoiceType']).Selected.agg(Count='sum',Denominator='size').reset_index(); a[table]['Rate']=a[table].Count/a[table].Denominator
    b=t['BarrierChoices'].merge(r[['RespondentKey','Region']],on='RespondentKey',validate='many_to_one'); a['Barrier by Region']=b.groupby(['Region','Barrier','ChoiceType']).Selected.agg(Count='sum',Denominator='size').reset_index(); a['Barrier by Region']['Rate']=a['Barrier by Region'].Count/a['Barrier by Region'].Denominator
    a['BarrierChange']=distribution(t['BarrierChange'],['Barrier'],'Answer'); b=a['BarrierChange'].copy(); b['Direction']=b.Answer.map({'Significantly improved':'Improved','Somewhat improved':'Improved','Significantly worsened':'Worsened','Somewhat worsened':'Worsened','Stayed about the same':'Unchanged','Not a barrier for me':'Not a barrier'}); a['Barrier Direction']=b.groupby(['Barrier','Direction']).agg(Count=('Count','sum'),Denominator=('Denominator','first')).reset_index(); a['Barrier Direction']['Rate']=a['Barrier Direction'].Count/a['Barrier Direction'].Denominator
    h=year(t['TimeAllocation']); a['TimeAllocation']=h[h.PairValid.eq(1)].groupby(['SurveyYear','Activity','WorkMode']).Hours.agg(MeanHours='mean',ValidPairs='count').reset_index()
    a['Policies']=distribution(t['Policies'],['Item'],'Answer')
    return a

def validate(t,root=ROOT):
    r=t['Respondents']; raw={y:pd.read_csv(root/'01_Raw_Data'/f'{y}_rws.csv') for y in (2020,2021)}; tests=[]
    def check(name,source,model,unit='Count'):
        tests.append((name,float(source),float(model),unit,'PASS' if np.isclose(source,model,atol=1e-9) else 'FAIL'))
    check('Total responses',sum(map(len,raw.values())),r.RespondentKey.nunique()); check('Unique key duplicates',0,r.RespondentKey.duplicated().sum())
    for y,d in raw.items():
        sub=r[r.SurveyYear.eq(y)]; check(f'{y} response count',len(d),len(sub)); check(f'{y} duplicate raw IDs',0,d.iloc[:,0].duplicated().sum()); check(f'{y} duplicate raw rows',0,d.duplicated().sum()); check(f'{y} missing raw IDs',0,d.iloc[:,0].isna().sum())
        for label,i,c in [('More productive',32 if y==2020 else 107,'Productivity'),('Reported remote work',20 if y==2020 else 11,'Participation')]:
            s=d.iloc[:,i].str.strip(); n=s.str.contains('more productive',regex=False,na=False).sum() if c=='Productivity' else (s.notna()&~s.str.startswith('Rarely or never',na=False)).sum(); check(f'{y} {label}',n,sub[c].eq(label).sum()); check(f'{y} {label} rate',n/s.notna().sum(),sub[c].eq(label).sum()/sub[c].notna().sum(),'Rate')
        i=28 if y==2020 else 13; check(f'{y} future valid',d.iloc[:,i].notna().sum(),sub.FuturePreference.notna().sum());
        for act,wi,ri in ([('Working',34,38),('Preparing and commuting',33,37),('Personal and family time',35,39),('Caring and domestic responsibilities',36,40)] if y==2020 else [('Working',38,43),('Preparing and commuting',37,42),('Personal and family time',40,45),('Caring and domestic responsibilities',39,44),('Sleep',41,46)]):
            w,p=pd.to_numeric(d.iloc[:,wi],errors='coerce'),pd.to_numeric(d.iloc[:,ri],errors='coerce'); ok=w.between(0,24)&p.between(0,24); h=t['TimeAllocation']; h=h[h.RespondentKey.str.startswith(str(y))&h.Activity.eq(act)&h.PairValid.eq(1)]; check(f'{y} {act} paired n',ok.sum(),h[h.WorkMode.eq('Remote')].Hours.count()); check(f'{y} {act} remote hours',p[ok].mean(),h[h.WorkMode.eq('Remote')].Hours.mean(),'Hours'); check(f'{y} {act} workplace hours',w[ok].mean(),h[h.WorkMode.eq('Workplace')].Hours.mean(),'Hours')
    d=raw[2021]; p=t['Policies']
    for i,item,answers in [(14,'Policy updated',['Yes']),(15,'Split-day hybrid experience',['Yes']),(18,'Required workplace attendance',['Yes']),(24,'Policy sentiment',['Strongly Positive','Somewhat Positive']),(32,'Perceived employer benefit',['Strongly Positive','Somewhat Positive'])]:
        s=d.iloc[:,i].str.strip(); m=p[p.Item.eq(item)].Answer; check(item+' rate',s.isin(answers).sum()/s.notna().sum(),m.isin(answers).sum()/m.notna().sum(),'Rate')
    for i,item in [(16,'Actual split-day frequency'),(17,'Preferred split-day frequency'),(19,'Required workplace time')]: check(item+' valid count',d.iloc[:,i].notna().sum(),p[p.Item.eq(item)].Answer.notna().sum())
    b=t['BarrierChange']; idx=next(i for i,c in enumerate(d.columns) if 49<=i<65 and 'Feeling left out' in c); s=d.iloc[:,idx].str.strip(); m=b[b.Barrier.str.contains('Feeling left out')].Answer; ans=['Somewhat worsened','Significantly worsened']; check('Isolation worsened rate',s.isin(ans).sum()/s.notna().sum(),m.isin(ans).sum()/m.notna().sum(),'Rate')
    for name in ['WorkPatterns','Experience','TimeAllocation','BarrierChoices','BarrierChange','AspectChoices','Policies']: check(name+' orphan keys',0,(~t[name].RespondentKey.isin(r.RespondentKey)).sum())
    return pd.DataFrame(tests,columns=['Test','Raw or expected','Cleaned result','Unit','Status'])
if __name__=='__main__':
    t=load(); a=summarize(t); v=validate(t); v.to_csv(ROOT/'06_Validation'/'Independent_Checks.csv',index=False); print(v.to_string(index=False)); assert v.Status.eq('PASS').all()
