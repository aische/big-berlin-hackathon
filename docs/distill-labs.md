One-liner

Build an AI app that works with no internet: fine-tune a small model with distil labs and run it on

your own laptop (or phone).

The problem

Most AI apps send every request to a big cloud LLM. Your data leaves the device, every call

costs money, and nothing works when the connection drops. For focused tasks (sorting,

labeling, extracting, following commands) a small model trained for the job is often as accurate

as the big one, and small enough to run on your own machine.

Your goal

Pick one job your app needs a model for. Define what the model has to do, write a few

examples and fine-tune a small model with distil labs. Then build an app around it that runs

locally, and show that your model holds up against a big cloud model on your task.

Ideas

Inbox sorter that labels your email as it arrives

Voice commands for your laptop

Redactor that masks names and personal details in documents

Bank transaction categorizer

Field notes to structured reports, with no signal

Action items from meeting transcripts

Scam message filter on your phone

Plain English to shell commands

<br />
How it works

1. Sign up for distil labs and get $200 in free credits (no card).

- if some one run out of

these credits we can top up them.

2. Describe your task and write a small set of examples. A few dozen is enough to start.3. distil labs uses a large teacher model to create more training data, then fine-tunes a

small model for your task.

4. Download your model and run it on your machine. The quickstart shows how.

<br />
Why this is hard

Define the task before you train. You need clear inputs, expected outputs and a
held-out test set, all in a few hours.

Pick the right model size. Models around 350M handle classification and can even run
on a phone. Voice and longer answers need around 4B, which is slow on most laptops. If

your laptop can't handle it, host the model on distil labs during the hack.

Plan around training time. Start your first training run early on Saturday and build the
app while it trains.

What we provide

distil labs credits: $200 free on signup, no card

A hackathon.md quickstart from task to a model running on your laptop

The example apps above, as starting points

Starter datasets for teams without their own data

distil labs engineers on site and in Slack all weekend

To enter

Train your model with distil labs and use it in your demo.

Show how your model does against the base model on a few held-out examples.

Judging criteria

Technical execution, 40%: a working demo, plus a measured improvement over the

base model on held-out examples

Real-world usefulness, 30%

Creativity, 30%

Bonus: Vibes