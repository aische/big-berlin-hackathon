/** Presentation bookkeeping only; it never filters or changes evidence. */
export class FeedArrivalTracker {
  private context='';
  private time=-Infinity;
  private visible=new Set<string>();
  update(context:string,time:number,ids:string[]){
    const reset=context!==this.context||time<this.time;
    const arrivals=new Set(reset?[]:ids.filter(id=>!this.visible.has(id)));
    this.context=context;this.time=time;this.visible=new Set(ids);
    return {reset,arrivals};
  }
}
export type ModelPresentationState='awaiting'|'running'|'returned'|'unavailable';
export function modelPresentationState(prediction:{mode:string;prediction:string|null}|undefined,running:boolean):ModelPresentationState{
  if(running)return 'running';
  if(prediction?.mode==='unavailable')return 'unavailable';
  if(prediction?.prediction)return 'returned';
  return 'awaiting';
}

/** Never publish partial final-test metrics, even if an API accidentally includes them. */
export function publishedEvaluation<T extends {status:string;metrics?:Record<string,unknown>;teacher?:unknown;verdict?:string;gates?:unknown}>(evaluation:T|undefined){
  const complete=evaluation?.status==='complete';
  return {complete,metrics:complete?evaluation?.metrics||{}:{},teacher:complete?evaluation?.teacher:undefined,verdict:complete?evaluation?.verdict||'COMPLETE':'PENDING',gates:complete?evaluation?.gates:undefined};
}
const statusText=(value:unknown)=>typeof value==='string'&&value.trim()?value.trim():undefined;
export function modelCaptions(training:Record<string,unknown>={}){
  const selected=statusText(training.selected_model),name=statusText(training.model_name);
  const known=(s:string|undefined)=>s&&!/pending|selection/i.test(s)?s:undefined;
  const base=known(statusText(training.base_model_name))||known(name);
  const student=known(selected)==='tuned'?known(name):known(selected);
  return {base:base?`${base} · before training`:'Base model · selection pending',student:student?`${student} · after training`:'Student model · selection pending'};
}
export function matchedTeacher(evaluation:{status:string;teacher?:{status:string;split:string}}|undefined){
  return evaluation?.status==='complete'&&evaluation.teacher?.status==='complete'&&evaluation.teacher.split==='test'?evaluation.teacher:undefined;
}
export function trainingCounts(training:Record<string,unknown>={}){
  const count=(v:unknown)=>typeof v==='number'&&Number.isInteger(v)&&v>=0?v:undefined;
  return {rows:count(training.training_rows),accepted:count(training.teacher_accepted_rows)};
}

export function publishedComparisons(evaluation:{status:string;shift_claim?:{verdict:string};simple_baselines?:Record<string,Record<string,{macro_f1:number;n:number}>>}|undefined){
  if(evaluation?.status!=='complete')return {shift:undefined,baseline:undefined};
  return {shift:evaluation.shift_claim,baseline:evaluation.simple_baselines?.matched_training_unigram_nb};
}
export function costPresentation(training:Record<string,unknown>={}){
  const dollars=(v:unknown)=>typeof v==='number'&&Number.isFinite(v)&&v>=0?'$'+v.toFixed(3):undefined;
  const scope=statusText(training.accounting_scope)||statusText(training.actual_debit_scope);
  return {reserved:dollars(training.spent_usd),actual:dollars(training.actual_debit_usd),scope};
}
