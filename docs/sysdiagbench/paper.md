# Original SysDiagBench paper — extracted full text

Source: https://arxiv.org/pdf/2410.09084v1

Agent-readable extraction from the unchanged original PDF. Page boundaries are retained; tables, equations and reading order may require consulting the PDF. This is extracted source text, not our analysis.

## PDF page 1

Diagnosing Robotics Systems Issues with Large Language Models
Jordis Emilia Herrmann†1, Aswath Mandakath Gopinath 1,2
Mikael Norrlof 1, Mark Niklas Müller 3,4
1 ABB Robotics 2 Linköping University 3 LogicStar.ai 4 ETH Zurich
Abstract
Quickly resolving issues reported in industrial
applications is crucial to minimize economic
impact. However, the required data analysis
makes diagnosing the underlying root causes
a challenging and time-consuming task, even
for experts. In contrast, large language mod-
els (LLMs) excel at analyzing large amounts
of data. Indeed, prior work in AI-Ops demon-
strates their effectiveness in analyzing IT sys-
tems. Here, we extend this work to the chal-
lenging and largely unexplored domain of
robotics systems. To this end, we create SYS-
DIAGBENCH , a proprietary system diagnostics
benchmark for robotics, containing over 2 500
reported issues. We leverage SYSDIAGBENCH
to investigate the performance of LLMs for root
cause analysis, considering a range of model
sizes and adaptation techniques. Our results
show that QL ORA finetuning can be sufficient
to let a 7B-parameter model outperform GPT-
4 in terms of diagnostic accuracy while being
significantly more cost-effective. We validate
our LLM-as-a-judge results with a human ex-
pert study and find that our best model achieves
similar approval ratings as our reference labels.
1 Introduction
Identifying the root cause for issues with complex
industrial systems is a time-critical task but chal-
lenging and time-consuming for human experts as
they struggle with the required analysis of large
amounts of log data which large language models
(LLMs) excel at. Indeed, there is substantial work
in AI-Ops exploring automated diagnostics for IT
systems (Díaz-de-Arcaya et al., 2024; Zhaoxue
et al., 2021). However, the challenging domain
of robotics systems remains largely unexplored.
This Work: Automated Diagnostics for Robotics
Systems To address this challenge, we create
SYSDIAGBENCH , a proprietary benchmark for di-
agnosing root causes of complex robotics systems
†Correspondence author: jordis.herrmann@se.abb.com
failures, containing over 2 500real-world issues. In
particular, each instance corresponds to a support
ticket, containing an issue description, a set of log
files, communications with the support engineers,
a reference root cause extracted from expert discus-
sions, and the ultimate issue resolution. The goal in
SYSDIAGBENCH is to predict the root cause under-
lying the reported issue, given only the information
available at the creation of the ticket.
LLM-Based Diagnostics We leverage SYSDI-
AGBENCH to investigate multiple LLM-based diag-
nostic approaches in the robotics setting, using both
LLM-as-a-judge (Zheng et al., 2023) and human
experts for evaluation. In particular, we consider
a range of model sizes and adaptation techniques
from zero-shot prompting to full finetuning, to as-
sess their cost-performance trade-off. Interestingly,
we observe that even QLORA (Dettmers et al.,
2023) can be sufficient to let a7B-parameter model
outperform GPT-4 in terms of diagnostic accuracy
while being significantly more cost-effective. Vali-
dating our results in an expert study, we find that
LLM-as-a-judge scores correlate well with human
expert ratings, with our reference labels matching
the experts’ analysis in over half the cases and our
best model achieving similar approval ratings as
these reference labels.
Key Contributions Our key contributions are:
• We create SYSDIAGBENCH , a proprietary
benchmark for automated root cause analy-
sis of robotics systems, based on thousands of
real-world issues (Section 3).
• We propose a range of LLM-based diagnostic
tools (Section 4).
• We leverage SYSDIAGBENCH to analyze
these techniques and identify the most effec-
tive and efficient strategies (Section 5).
• We validate the effectiveness of our approach
using a human expert study (Section 6).
1
arXiv:2410.09084v1  [cs.CL]  6 Oct 2024

## PDF page 2

2 Related Work
AI-Ops leverages machine learning (ML) in IT
operations (Díaz-de-Arcaya et al., 2024) to analyze
large amounts of semi-structured data such as logs
and traces (Zhaoxue et al., 2021) with the goal of
discovering anomalies and their root causes. As
many traditional ML methods require structured
data, AI-Ops long focused on developing methods
enhancing (Yuan et al., 2012; Zhao et al., 2017) and
parsing (He et al., 2017; Messaoudi et al., 2018)
log files, using well-established methods such as
SVMs (Zhang and Sivasubramaniam, 2008; Zuo
et al., 2020), simple clustering techniques (Zhao
et al., 2019; Lou et al., 2010), and decision tree (en-
sembles) (Chen et al., 2004) for the actual analysis.
LLM-based Approaches As LLMs can directly
process the semi-structured log data, they have re-
cently gained popularity in the field (Shao et al.,
2022; Chen and Liao, 2022; Lee et al., 2023;
Ott et al., 2021). As a representative example,
Gupta et al. (2023) use an encoder architecture,
pre-trained on a large amount of log data, to com-
pute embeddings for further analysis. In contrast to
these methods, we propose to directly predict root
causes from log data.
3 S YSDIAGBENCH : A Benchmark for
Robotics System Diagnostics
SYSDIAGBENCH is a proprietary system diagnos-
tics benchmark focusing on root causes (RC) pre-
diction for real-world robotics issues, constructed
from a decade of industry data. Concretely, each
SYSDIAGBENCH instance corresponds to a sup-
port ticket and contains a detailed problem descrip-
tion, a set of log files from the affected system, and
a reference root cause description. Below, we first
describe the information contained in a ticket and
then the process of constructing SYSDIAGBENCH .
Unfortunately, the underlying data cannot be pub-
lished at this point due to privacy concerns.
Support Tickets A ticket is created when a re-
ported issue cannot be resolved by the service sup-
port engineers and as a result needs to be escalated
to the product development team. Every ticket con-
tains metadata on the affected system (e.g. the
robot and application type), a detailed problem
description, and a system diagnostic file captur-
ing the system state after the issue occurred. For
SYSDIAGBENCH , we consider three log files con-
tained in the system diagnostic that are commonly
analyzed by experts when investigating a ticket.
Historic Tickets
Problem
Description
Expert
Discussion
Customer
Communication
Issue
Resolution
System Diagnostic
Log X
Root Cause
Description
GPT-4
Figure 1: Visualization of the label extraction process
for historic tickets based on querying a strong LLM.
Note that during inference time only the grey, but not
the blue, boxes are available.
The elog logs all error, warning, and information
events that occur during the operation of the system.
The print-spool logs all outputs that are written
to the console during the operation of the system.
The startup logs all events that occur during the
startup of the system. All three log types contain
a significant amount of data at average lengths of
37k, 23k, and 8.1k tokens, respectively.
Historic Tickets which were already resolved
successfully additionally contain the discussion
among the experts working on the issue, communi-
cation with the support engineers, and final resolu-
tion of the issue. However, as even these historic
tickets generally do not contain a description of
the root cause (RC), we need to extract it from the
available information to obtain a reference label.
3.1 Benchmark Construction
To create SYSDIAGBENCH , we collected over
12 000historic tickets and filtered out those that
do not contain a system diagnostic with an elog,
pspool, and startup file, leaving us with 2 585,
split into a training, validation, and test set corre-
sponding to 75%, 5%, and 20%, respectively.
Root Cause Extraction To extract a concise root
cause description from a historic ticket, we lever-
age a strong LLM (GPT-4 ) (illustrated in Figure 1).
Concretely, we query the LLM with the problem
description, expert discussion, support engineer
communication, and final resolution using a chain-
of-thought (CoT) prompt (Wei et al., 2022), in-
structing the model to carefully analyze all pro-
vided information before describing the root cause
(see Appendix B.1 for more details). We highlight
that the information used to create these labels is
not available when a ticket is created and can thus
not be used to predict the RC at inference time. Fi-
nally, we validate the quality of the extracted root
causes in a human study in Section 6.
2

## PDF page 3

3.2 Evaluation Metrics
Evaluating root cause correctness is inherently chal-
lenging, as descriptions of the same, correct root
cause can be highly diverse, making similarity mea-
sures such as the ROUGE score (Lin, 2004) unsuit-
able. Further, there is frequently a trade-off be-
tween specificity and correctness, i.e., generic de-
scriptions can be correct yet unhelpful, while very
precise ones may get minor details wrong while
still being overall very helpful. We thus adopt an
LLM-as-a-judge evaluation (Zheng et al., 2023)
asking a model to judge the similarity between the
predicted and the reference RC on a scale of 1 to
10 (see Appendix B.3 for details). We report the
mean similarity score (M SS) with respect to the
reference labels as our primary evaluation metric
and validate it against human experts in Section 6.
4 LLM-Based Systems Diagnostic
In this section, we describe the system diagnostic
approaches we evaluated on SYSDIAGBENCH .
4.1 Input Preprocessing and Prompting
For both training and inference, we preprocess all
log files by removing timestamps, dates, and se-
quence numbers. We further remove all consecu-
tive duplicate lines and filter the elog to only in-
clude error and warning but not information events,
as these are most likely to be relevant for diagnos-
ing the root cause. As both the print-spool and
startup frequently contain tens of thousands of
lines, we only retain the 10 lines before and after
each error or warning event in theelog file. Finally,
while the original elog file contains only integer
error IDs, we map these to human-readable error
descriptions using a lookup table. This preprocess-
ing reduces the mean total token count of the log
files per ticket from 68k to 16k tokens, with the
distribution change illustrated in Figure 2.
The LLM input is now constructed by combin-
ing a detailed CoT instruction (Wei et al., 2022)
with a context of the preprocessed log files and
the issue description (see Appendix B.2 for more
details). Despite our preprocessing, the resulting
inputs frequently exceed 8k ( 68%) and even 32k
(9%) tokens (see Figure 2), requiring models with
large context capabilities for processing.
4.2 Training for System Diagnostics
While modern LLMs have impressive zero-shot ca-
pabilities (Kojima et al., 2022), adapting them to
specific tasks (Zhao et al., 2024) can improve their
0 50000 100000
Number of Input Tokens
0
250
500 Token Count Frequency
32k
8k processed
raw
Figure 2: Token count distribution of processed finetun-
ing inputs (blue) and corresponding raw logs (red).
performance significantly. However, the long in-
put lengths make in-context learning, e.g., via few-
shot prompting, unpractical for system diagnostics.
We, thus, consider three adaptation techniques, full
finetuning (FFT), LORA (Hu et al., 2022), and
QLORA (Dettmers et al., 2023), with different
performance-cost trade-offs (see Appendix A).
5 Experimental Evaluation
Below, we discuss the experimental setup and key
results. For more details on setup and extended re-
sults, please see Appendices C and D, respectively.
Experimental Setup We consider MISTRAL -
LITE -7B (Yin Song and Chen Wu and Eden Duthie,
2023), MIXTRAL -8X7B (Jiang et al., 2024), and
GPT-4 (OpenAI, 2023), using Axolotl (2024) for
finetuning on 2 to 8 NVIDIA A100s. We train for
3 epochs and unless indicated otherwise, use rank
r = 32for (Q)LORA and NFloat4 + DQ (double
quantization) for QL ORA.
Table 1: Mean similarity score M SSfor different mod-
els and adaptation methods on SYSDIAGBENCH .
Model Base FFT L ORA QL ORA
MISTRAL -LITE -7B 2.39 2 .94 3 .07 3.27
MIXTRAL -8X7B 2.25 2 .69 2 .24 2 .30
GPT-4 2.52 - - -
System Diagnostic Performance We compare
the performance of different models and train-
ing methods in Table 1. Interestingly, we find
that the smaller MISTRAL -LITE -7B outperforms
MIXTRAL -8 X7B across all adaptation settings.
We hypothesize this is because it was specifically
trained for long context capabilities, crucial for
analyzing long log files. While GPT-4 is the best-
performing base model, we find that our finetuned
models outperform it by a significant margin, with
QLORA training yielding the best performance.
Rank Deficiency as Regularization Observing
that LORA and QL ORA outperform full finetun-
ing for MISTRAL -LITE -7B (see Table 1), we in-
vestigate the impact of the LORA rank r on the
model’s performance, illustrating results in Fig-
ure 3. We find that while a smaller rank improves
3

## PDF page 4

8 16 32
Lora Rank r
2.8
3.1
3.4 Mean Similarity Score M SS
LoRA
QLoRA
FFT
Figure 3: Mean similarity score of MISTRAL -L ITE -7B
for LORA and QL ORA training depending on rank r.
performance for LORA, there is only a minimal
effect for QL ORA. As both a reduced rank and
quantization act as regularizers, we conclude that
QLORA is already at optimal regularization, while
LORA still benefits from further regularization.
6 Human Study
We conduct a study with human experts to answer
the following three questions: Q1: Are the auto-
matically extracted reference labels accurate? Q2:
Does our LLM-as-a-judge evaluation correlate well
with human expert ratings? And Q3: Are our best
models helpful in root cause analysis?
Study Setup We ask 10 experts to solve a sub-
set of tickets, leading to n = 53answer sets. We
provide the experts with all the tools they typically
use to resolve issues and the full historic ticket data.
We then ask them to describe the issue’s RC and
judge their confidence. Next, we let them assess
our reference label, in terms of helpfulness (yes, no,
maybe), correctness (on a scale from 1 to 10), and
preference compared to their own answer. Where
available, we let them assess their colleague’s RC,
in the same way. Finally, we let them rate the RCs
generated by our four best models on the same
scale. See Appendix E for more details.
Q1: Reference RC Quality Asked directly,
whether our reference RC was correct, experts
agreed (yes or maybe) in 49% of cases, saying
it was as good as their own assessment in 55% of
cases, but only as good as their colleague’s in 29%.
Interestingly, they still assigned a higher or equal
score to our reference RC (6.0 on average) than to
their colleagues’ RC (7.9 average) in 43% of cases.
Combined with experts only being highly (moder-
ately) confident in their assessment 32% (58%) of
the time, this suggests that diagnosing root causes
is a particularly hard task, with our reference labels
having high but not perfect quality.
Q2: LLM-as-a-Judge Evaluation While overall
M SS(LLM-as-a-judge) and mean expert ratings
induce the same ranking, the M SSevaluated on
Mixtral FFT
MistralLite FFT
MistralLite LoRA
MistralLite QLoRA
8% 28% 64%
17% 25% 58%
21% 28% 51%
25% 23% 53%
Model better
Model equal
Model worse
Figure 4: Frequency of human experts rating predicted
RCs higher (blue), equal (orange), and lower (red) than
our reference RC.
the samples considered by the experts ranks the
fully finetuned MISTRAL -LITE -7B first instead of
third. Comparing per-sample ratings, we find a cor-
relation of ρ = 0.20, increased to 0.34 on samples
where our reference labels are considered correct
by the experts. This matches the per-sample corre-
lation of human expert scores of ρ = 0.32. These
results suggest that our LLM-as-a-judge evalua-
tion is a good proxy for a human expert judgment
where we have reliable reference labels and allows
for reliably comparing models.
Q3: Model Helpfulness We compare the expert
ratings of our reference and predicted RCs in Fig-
ure 4 and observe that the RCs predicted by our best
two models match the reference labels extracted by
GPT-4 with hindsight knowledge in half the cases.
We further find that even when the reference labels
are considered incorrect, there are instances where
the predicted RCs are rated highly (see Figure 9
in Appendix D). For these instances, we found by
manual inspection, that our models were able to
leverage a deeper understanding of the log files
to identify the underlying RC. These results sug-
gest that our models can provide valuable insights
and help experts in diagnosing the root causes of
complex robotics systems issues.
7 Conclusion
We created SYSDIAGBENCH , a benchmark for
robotics systems diagnostics, containing over2 500
real-world issues. We leveraged SYSDIAGBENCH
to investigate the performance of large language
models (LLMs) for automated root cause analysis,
considering a range of model sizes and adaptation
techniques. Our results show that QLORA fine-
tuning allows a 7B-parameter model to outperform
GPT-4 in terms of diagnostic accuracy while being
significantly more cost-effective. We validated our
results with an expert study and found that while
both our reference label extraction and LLM-as-a-
judge evaluation cannot replace human experts, our
best models can provide valuable insights.
4

## PDF page 5

8 Limitations
As no ground truth root cause annotations exist for
(historic) tickets, we generated reference labels for
SYSDIAGBENCH using a strong LLM to extract
them from the rich data available for historic tickets.
While the human expert study shows the generated
labels to be as good as an expert’s analysis in over
half the cases, they are not perfect. In particular,
they are only considered correct (yes or maybe)
49% of the time by the experts. Using multiple
experts to annotate the same tickets could have
improved the quality of the reference labels and
thus both the performance of our finetuned models
and the evaluation quality, but this was not feasible
due to the significant effort required to annotate
tickets and time constraints of available experts.
Further, even for correct reference labels, the
LLM-as-a-judge evaluation is not perfect. While
we achieve a high correlation of ρ = 0.57 between
the M SSand mean expert ratings when only con-
sidering samples with correct (yes or maybe) ref-
erence labels, the per-sample correlation remains
at a moderate ρ = 0.20. However, even the inter-
expert correlation of ρ = 0.77 for mean scores
and ρ = 0.32 for per-sample correlation, remains
far from perfect, highlighting again the difficulty
of accurately assessing root causes. We conclude
that while the LLM-as-a-judge evaluation is a valu-
able tool for comparing different models, it cannot
substitute expert human judgment, especially for
sample-level comparison. We note that for reliable
sample-level comparison, a panel of experts would
be needed.
Finally, we only consider two base models and
a limited number of hyperparameters for our ex-
periments due to both budget and time constraints.
While we find for MISTRAL -LITE -7B that LORA
and QLORA finetuning perform exceptionally
well, even outperforming full finetuning, this was
not the case for MIXTRAL -8 X7B. While we hy-
pothesize that this is due to MISTRAL -LITE -7B ’s
training specifically for long context retrieval tasks,
a detailed study of this effect is out of scope here
and left for future work.
9 Ethical Considerations and Broader
Impact
Ethical Considerations The dataset underlying
SYSDIAGBENCH contains real-world support tick-
ets from a robotics company, which may contain
sensitive information about the company’s products
and customers, thus precluding its public release.
To mitigate the risk of privacy breaches during
internal use, we have anonymized all tickets by
removing all personally identifying information
fields.
For our human expert study, we have recruited
internal experts from the robotics company’s prod-
uct team, who regularly handle the support tickets
constituting SYSDIAGBENCH . We have obtained
informed consent from all participants and have
anonymized the expert’s analysis before sharing it
with other experts for the inter-expert assessment.
All experts were paid their regular wages during
their participation in the study.
Broader Impact While we demonstrate the ef-
fectiveness of LLM-based systems for the auto-
mated diagnostics of robotics systems, we also
highlight their limitations. In particular, we show
that while LLMs can achieve moderately high per-
formance and even match experts in some cases,
they are unable to fully replace the expert’s analy-
sis. We thus expect that LLM-based tools will soon
become useful aids for human experts, but not fully
replace them in the foreseeable future, similar to
many other domains.
5

## PDF page 6

References
Axolotl. 2024. https://github.com/
OpenAccess-AI-Collective/axolotl, accessed:
2024-03-01.
Mike Y . Chen, Alice X. Zheng, Jim Lloyd, Michael I.
Jordan, and Eric A. Brewer. 2004. Failure diagnosis
using decision trees. In Proc. of ICAC.
Song Chen and Hai Liao. 2022. Bert-log: Anomaly de-
tection for system logs based on pre-trained language
model. Appl. Artif. Intell., (1).
Tim Dettmers, Artidoro Pagnoni, Ari Holtzman, and
Luke Zettlemoyer. 2023. Qlora: Efficient finetuning
of quantized llms. In Proc. of NeurIPS.
Josu Díaz-de-Arcaya, Ana I. Torre-Bastida, Gorka
Zárate, Raúl Miñón, and Aitor Almeida. 2024. A
joint study of the challenges, opportunities, and
roadmap of mlops and aiops: A systematic survey.
ACM Comput. Surv., (4).
Elias Frantar, Saleh Ashkboos, Torsten Hoefler, and
Dan Alistarh. 2022. GPTQ: accurate post-training
quantization for generative pre-trained transformers.
CoRR, abs/2210.17323.
Pranjal Gupta, Harshit Kumar, Debanjana Kar, Karan
Bhukar, Pooja Aggarwal, and Prateeti Mohapatra.
2023. Learning representations on logs for aiops. In
Proc. of CLOUD.
Pinjia He, Jieming Zhu, Zibin Zheng, and Michael R.
Lyu. 2017. Drain: An online log parsing approach
with fixed depth tree. In Proc. of ICWS.
Edward J. Hu, Yelong Shen, Phillip Wallis, Zeyuan
Allen-Zhu, Yuanzhi Li, Shean Wang, Lu Wang, and
Weizhu Chen. 2022. Lora: Low-rank adaptation of
large language models. In Proc. of ICLR.
Albert Q. Jiang, Alexandre Sablayrolles, Antoine
Roux, Arthur Mensch, Blanche Savary, Chris Bam-
ford, Devendra Singh Chaplot, Diego de Las Casas,
Emma Bou Hanna, Florian Bressand, Gianna
Lengyel, Guillaume Bour, Guillaume Lample,
Lélio Renard Lavaud, Lucile Saulnier, Marie-
Anne Lachaux, Pierre Stock, Sandeep Subramanian,
Sophia Yang, Szymon Antoniak, Teven Le Scao,
Théophile Gervet, Thibaut Lavril, Thomas Wang,
Timothée Lacroix, and William El Sayed. 2024. Mix-
tral of experts. CoRR, abs/2401.04088.
Carlos E. Jimenez, John Yang, Alexander Wettig,
Shunyu Yao, Kexin Pei, Ofir Press, and Karthik
Narasimhan. 2023. Swe-bench: Can language
models resolve real-world github issues? CoRR,
abs/2310.06770.
Diederik P. Kingma and Jimmy Ba. 2015. Adam: A
method for stochastic optimization. In Proc. of ICLR.
Takeshi Kojima, Shixiang Shane Gu, Machel Reid, Yu-
taka Matsuo, and Yusuke Iwasawa. 2022. Large lan-
guage models are zero-shot reasoners. In Proc. of
NeurIPS.
Yukyung Lee, Jina Kim, and Pilsung Kang. 2023.
Lanobert: System log anomaly detection based on
BERT masked language model. Appl. Soft Comput.
Chin-Yew Lin. 2004. ROUGE: A package for automatic
evaluation of summaries. In Text Summarization
Branches Out.
Ji Lin, Jiaming Tang, Haotian Tang, Shang Yang,
Xingyu Dang, and Song Han. 2023. AWQ: activation-
aware weight quantization for LLM compression and
acceleration. CoRR, abs/2306.00978.
Ilya Loshchilov and Frank Hutter. 2019. Decoupled
weight decay regularization. In Proc. of ICLR.
Jian-Guang Lou, Qiang Fu, Shengqi Yang, Ye Xu, and
Jiang Li. 2010. Mining invariants from console logs
for system problem detection. In Proc. of USENIX.
Salma Messaoudi, Annibale Panichella, Domenico
Bianculli, Lionel C. Briand, and Raimondas Sas-
nauskas. 2018. A search-based approach for accurate
identification of log message formats. In Proc. of
ICPC.
OpenAI. 2023. GPT-4 technical report. CoRR,
abs/2303.08774.
Harold Ott, Jasmin Bogatinovski, Alexander Acker,
Sasho Nedelkoski, and Odej Kao. 2021. Robust and
transferable anomaly detection in log data using pre-
trained language models. CoRR, abs/2102.11570.
Eunhyeok Park, Sungjoo Yoo, and Peter Vajda. 2018.
Value-aware quantization for training and inference
of neural networks. In Proc. of ECCV.
Samyam Rajbhandari, Jeff Rasley, Olatunji Ruwase,
and Yuxiong He. 2020. Zero: memory optimizations
toward training trillion parameter models. In Proc.
of SC.
Jeff Rasley, Samyam Rajbhandari, Olatunji Ruwase,
and Yuxiong He. 2020. Deepspeed: System opti-
mizations enable training deep learning models with
over 100 billion parameters. In Proc. of KDD.
Yangyi Shao, Wenbin Zhang, Peishun Liu, Ren Huyue,
Ruichun Tang, Qilin Yin, and Qi Li. 2022. Log
anomaly detection method based on bert model opti-
mization. In Proc. of CLOUD. IEEE.
Xuezhi Wang, Jason Wei, Dale Schuurmans, Quoc V .
Le, Ed H. Chi, Sharan Narang, Aakanksha Chowd-
hery, and Denny Zhou. 2023. Self-consistency im-
proves chain of thought reasoning in language mod-
els. In Proc. of ICLR.
Jason Wei, Xuezhi Wang, Dale Schuurmans, Maarten
Bosma, Brian Ichter, Fei Xia, Ed H. Chi, Quoc V . Le,
and Denny Zhou. 2022. Chain-of-thought prompting
elicits reasoning in large language models. In Proc.
of NeurIPS.
6

## PDF page 7

Benfeng Xu, An Yang, Junyang Lin, Quan Wang, Chang
Zhou, Yongdong Zhang, and Zhendong Mao. 2023.
Expertprompting: Instructing large language models
to be distinguished experts. CoRR, abs/2305.14688.
Shunyu Yao, Dian Yu, Jeffrey Zhao, Izhak Shafran, Tom
Griffiths, Yuan Cao, and Karthik Narasimhan. 2023.
Tree of thoughts: Deliberate problem solving with
large language models. In Proc. of NeurIPS.
Yin Song and Chen Wu and Eden Duthie. 2023. ama-
zon/MistralLite.
Ding Yuan, Jing Zheng, Soyeon Park, Yuanyuan Zhou,
and Stefan Savage. 2012. Improving software diag-
nosability via log enhancement. ACM Trans. Comput.
Syst., (1).
Yanyong Zhang and Anand Sivasubramaniam. 2008.
Failure prediction in IBM bluegene/l event logs. In
Proc. of IPDPS.
Justin Zhao, Timothy Wang, Wael Abid, Geoffrey An-
gus, Arnav Garg, Jeffery Kinnison, Alex Sherstin-
sky, Piero Molino, Travis Addair, and Devvret Rishi.
2024. Lora land: 310 fine-tuned llms that rival gpt-4,
a technical report. ArXiv preprint, abs/2405.00732.
Xu Zhao, Kirk Rodrigues, Yu Luo, Michael Stumm,
Ding Yuan, and Yuanyuan Zhou. 2017. Log20: Fully
automated optimal placement of log printing state-
ments under specified overhead threshold. In Proc.
of SOSP.
Zilong Zhao, Sophie Cerf, Robert Birke, Bogdan Robu,
Sara Bouchenak, Sonia Ben Mokhtar, and Lydia Y .
Chen. 2019. Robust anomaly detection on unreliable
data. In Proc. of DSN.
Jiang Zhaoxue, Tong Li, Zhenguo Zhang, Jingguo Ge,
Junling You, and Liangxiong Li. 2021. A survey
on log research of aiops: Methods and trends. Mob.
Networks Appl., (6).
Lianmin Zheng, Wei-Lin Chiang, Ying Sheng, Siyuan
Zhuang, Zhanghao Wu, Yonghao Zhuang, Zi Lin,
Zhuohan Li, Dacheng Li, Eric P. Xing, Hao Zhang,
Joseph E. Gonzalez, and Ion Stoica. 2023. Judging
llm-as-a-judge with mt-bench and chatbot arena. In
Proc. of NeurIPS.
Denny Zhou, Nathanael Schärli, Le Hou, Jason Wei,
Nathan Scales, Xuezhi Wang, Dale Schuurmans,
Claire Cui, Olivier Bousquet, Quoc V . Le, and Ed H.
Chi. 2023. Least-to-most prompting enables com-
plex reasoning in large language models. In Proc. of
ICLR.
Yuan Zuo, Yulei Wu, Geyong Min, Chengqiang Huang,
and Ke Pei. 2020. An intelligent anomaly detection
scheme for micro-services architectures with tem-
poral and spatial data analysis. IEEE Trans. Cogn.
Commun. Netw., (2).
7

## PDF page 8

A Backgorund
Prompting Once the remarkable zero-shot capabilities of LLMs had been demonstrated (Kojima et al.,
2022), a wide range of prompting schemes was proposed that aim to elicit higher quality answers from the
same model by evoking a (more thorough) reasoning process (Wang et al., 2023; Yao et al., 2023; Xu et al.,
2023; Zhou et al., 2023). In particular, Chain-of-Thought (CoT) prompting (Wei et al., 2022) instructs the
model to "think step-by-step" when answering, which has been shown to improve performance on a wide
range of tasks, with multiple follow-up works trading-off increased inference cost and better performance
(Wang et al., 2023; Yao et al., 2023).
(Full) Finetuning If zero-shot performance is unsatisfactory and labeled training data is available, one
can continue training the model on the specific task at hand, a process known as finetuning. In particular,
full finetuning refers to training the entire model on the new task.
LORA However, the huge size of modern LLMs makes GPU memory a bottleneck for training, with
common optimizers like Adam (Kingma and Ba, 2015) and AdamW (Loshchilov and Hutter, 2019)
requiring three full precision values (the gradient, and its first and second moment) to be tracked for
every parameter. To alleviate this issue, LORA (Hu et al., 2022) proposes that instead of updating all
parameters in a weight matrix W ∈ Rn×n one only computes a low-rank update AB where A ∈ Rn×k
and B ∈ Rk×n with k ≪ n. We thus obtain the updated weight matrix as W ′ = W + AB and reduce
the memory footprint of the optimizer from O(n2) to O(nk). Finally, recent work has shown that LORA
can also be seen as a form of regularization that reduces forgetting and can thereby actually improve
performance (Jimenez et al., 2023).
Model Quantization and QLORA To reduce a model’s memory footprint not only during training but
also during inference, model quantization techniques have been proposed that reduce the precision of the
model’s weights and sometimes activations. In particular, representing the model’s weight matrices using
4-, 3-, or even 2-bit precision rather than the standard (for LLMs) 16-bit half-precision representation
can lead to significant memory savings (Park et al., 2018; Frantar et al., 2022; Lin et al., 2023). However,
quantization can also lead to a significant drop in performance, especially if applied after training. To
mitigate this issue, QLORA (Dettmers et al., 2023) proposes to quantize the weight matrices already
during training, allowing the half-precision LORA adapters to learn to correct for the quantization errors,
while still significantly reducing the memory footprint compared to standard LORA.
B Detailed Prompt descriptions
B.1 Root Cause Extraction
As described in Section 3.1, we extract the root cause (RC) from the historic tickets using a strong LLM
(GPT-4 ) by concatenating the problem description, expert discussion, customer communication, and the
final resolution with a chain-of-thought (CoT) prompt (Wei et al., 2022) instructing the model to carefully
analyze all provided information before generating a root cause description. We show the full prompt
used to this end in Figure 5.
B.2 Root Cuase Prediction
As described in Section 4, we use a range of LLMs to predict the root causes of the tickets in SYSDIAG-
BENCH . To this end, we use zero-shot prompting with the problem description and our preprocessed logs
(see Section 4). We show the full prompt used for this task in Figure 6.
B.3 LLM-as-a-Judge: Similarity Score Prediction
To assess the quality of generated root cause descriptions, we use a LLM-as-a-judge evaluation procedure
(Zheng et al., 2023) where we ask a model to judge the similarity between the predicted and the reference
root cause descriptions on a scale of 1 to 10. We show the full prompt used for this task in Figure 7.
8

## PDF page 9

An issue with an industrial grade robot is reported in the context below. What is
the root cause of the reported issue?
Let’s think step by step to answer this question. First, analyze each section in
the context and systematically identify root causes and their relative probability.
Remember that a section can have multiple root causes or no root causes at all.
Finally, pick the root cause with the highest relative probability and respond
with the root cause in JSON format with key as "Root Cause". If the root cause is
unknown, respond "Unknown root cause" in JSON format.
Context:
Section for conversation between customer representative and engineers: <CUSTOMER
COMMUNICATION>
Section for conversation between engineers:
<EXPERT DISCUSSION>
Section for analysis of issue:
<ISSUE RESOLTUION>
Figure 5: CoT prompt used for root cause extraction, where <PLACEHOLDERS> for data from the ticket are
marked red.
instruction: An issue with an industrial grade robot is reported in the input.
Determine the root cause for the reported issue.
input:
Elog log message:
<ELOG>
Error description:
<PROBLEM DESCRIPTION>
Startup log message:
<STARTUP>
Print spool log message:
<PRINT SPOOL>
output: <REFERENCE ROOT CAUSE>
Figure 6: Prompt used for training and inference, where <PLACEHOLDERS> for data from the ticket are marked
red and the <REFERENCE ROOT CAUSE> is only provided during training. Depending on the model, we use the
appropriate instruction template for both training and inference.
C Experimental Setup
Model Selection We select models based on three criteria: i) sufficient (≥ 32k tokens) context length,
ii) good general reasoning capabilities, and iii) a permissive license. Based on these criteria, we choose
MIXTRAL -8X7B* (Mixtral-8x7B-Instruct-v0.1 under Apache-2.0 License Jiang et al. 2024) and the
smaller MISTRAL -LITE -7B † (MistralLite under Apache-2.0 License Yin Song and Chen Wu and Eden
Duthie 2023), which was specifically finetuned for long context tasks. As a reference frontier model, we
consider GPT-4 ( gpt-4-32k-0613 OpenAI 2023).
Experimental Setup We use Axolotl (Axolotl, 2024) with DeepSpeed (Rajbhandari et al., 2020; Rasley
et al., 2020) for finetuning with AdamW (β1 = 0.9 and β2 = 0.95) (Loshchilov and Hutter, 2019) on 2 to
8 NVIDIA A100s. We train for 3 epochs at an effective batch size of 64 for full finetuning and 16 for
LORA and QLORA using an initial learning rate of 10−5 and a cosine decay with a warm-up ratio of
10%. Unless indicated otherwise, we use rank r = 32for LORA and QLORA and NFloat4 + DQ (double
*https://huggingface.co/mistralai/Mixtral-8x7B-Instruct-v0.1
†https://huggingface.co/amazon/MistralLite
9

## PDF page 10

Please act as an impartial judge and evaluate the similarity of the two analyses
provided below by two different AI assistants. Both were given the same data
related to an issue in a robotics system and asked to identify the root cause.
Your job is to evaluate and quantify the similarity between the two answers. Begin
your evaluation by comparing the two answers and identifying key differences. Do
not allow the length of the responses to influence your evaluation. Do not favor
certain names of the assistant. Be as objective as possible. After providing
your explanation, please rate the similarity on a scale of 1 to 10 by strictly
following this format: "[[rating]]", for example: "Rating: [[5]]".
[The Start of Analysis A]
<PREDICTED ROOT CAUSE>
[The End of Analysis A]
[The Start of Analysis B]
<REFERENCE ROOT CAUSE>
[The End of Analysis B]
Figure 7: Prompt used for LLM-as-a-judge evaluation, where <PLACEHOLDERS> are replaced with the issue
specific data.
quantization) for QL ORA.
Computational Requirements We provide an overview of the runtimes required for our different
training setups in Table 2.
Table 2: GPU (NVIDIA A100) hours required for different training setups.
Model Training Mode Training Time [h]
MISTRAL -LITE -7B
FFT 23
LORA 20
QL ORA 20
MIXTRAL -8X7B
FFT 64
LORA 40
QL ORA 40
D Extended Experimental Evaluation
Similarity Score Callibration We repeat the label extraction process described in Section 3.1 twice
more for each ticket, sampling at a temperature of t = 0.5, and compute similarity scores to the reference
label, obtained with greedy decoding. We thus obtain an M SS= 7.5, for root causes extracted by the
same strong model with access to the same information, yielding a reference for an excellent M SS.
Feature Importance Analysis To assess feature importance, we train MISTRAL -LITE -7B on different
feature subsets using LORA and report results in Table 3. We observe that the model’s performance drops
significantly when excluding the elog and Problem Description, indicating their importance. In contrast,
removing the startup and printspool improves the model’s performance, suggesting that while these
features may be helpful to debug compilation issues, they are less important for reported issues and can
even distract the model (Jimenez et al., 2023).
Distribution of Similarity Scores Illustrating performance distributions in Figure 8, we observe that
distributions are similar across all models with better models having significantly fewer very low (≤ 2)
scores and a uniform increase in the frequency of all higher scores (≥ 3).
Model Helpfulness Beyond the analysis in Section 5, we visualize the expert rating of their highest-
rated model depending on whether the experts consider our reference label to be correct in Figure 9.
We find that while average scores are higher when the reference label is considered correct, there is a
significant number of examples, where the predicted RC is highly rated even when the reference label is
10

## PDF page 11

Table 3: Mean similarity score of MISTRAL -L ITE -7B with L ORA training depending on features used.
Model M SS
All Features 3.07
without startup 3.17
without printspool 3.11
without elog 2.85
without Problem Description 2.58
without printspool and startup 3.22
1 2 3 4 5 6 7 8 9 10
Similarity Score
0
25
50 Frequency [%] GPT-4
ML Base
ML FFT
ML LoRA
ML QLoRA
Figure 8: Similarity score distribution of GPT-4 and variants of M ISTRAL -L ITE -7B (ML).
considered incorrect. By manual inspection, we find that in these cases, identifying the root cause required
understanding of the log files and was not possible from the expert discussion, communication with the
customer, and issue resolution alone, which was used for our reference label extraction. Together, these
results suggest that our models can provide valuable insights and help experts in diagnosing root causes of
complex robotics systems issues.
E Human Expert Study
We illustrate the survey interface including all questions in Figure 10. Unfortunately, we cannot provide
examples of the analyzed data and identified RCs due to the proprietary nature of the data.
11

## PDF page 12

1 2 3 4 5 6 7 8 9 10
Expert Rating
0
20
40
60 Frequency [%]
Yes Maybe No
Figure 9: Human expert rating of fully finetuned MISTRAL -L ITE -7B depending on whether they considered the
reference label to be correct (yes, maybe, or no).
Figure 10: Human expert study questions and interface.
12