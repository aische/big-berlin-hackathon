export type Station='infeed'|'filler'|'capper'|'inspection'|'outfeed';
export interface Event {id:string;t:number;station:Station;kind:string;message:string;values:Record<string,number|boolean|string>}
export interface Note {id:string;t:number;station:Station;author:string;text:string}
export interface Episode {id:string;family_id:string;split:string;variant:string;duration_s:number;cutoff_s:number;condition:string;events:Event[];notes:Note[];profile:Record<string,unknown>;input:string;evidence_ids:string[]}
export interface Prediction {mode:'live'|'recorded'|'unavailable';model:string;prediction:string|null;latency_ms?:number;error?:string}
export interface Metric {accuracy:number;macro_f1:number;valid_rate:number;n:number;per_class:Record<string,unknown>}
export interface TeacherBenchmark {status:string;split:string;model_name?:string;normalization?:string;metrics?:Record<string,{accuracy:number;macro_f1:number;n:number}>}
export interface ShiftClaim {verdict:string;demonstrated?:boolean;base_source_competent?:boolean;base_source_to_target_drop?:number}
export interface Evaluation {status:string;shift_claim?:ShiftClaim;simple_baselines?:Record<string,Record<string,Metric>>;verdict:string;teacher?:TeacherBenchmark;metrics?:Record<string,Metric>;predictions?:unknown[];gates?:unknown;limitations?:string[]}
export interface State {episodes:Episode[];labels:string[];dataset:Record<string,unknown>;training:Record<string,unknown>;evaluation:Evaluation}
