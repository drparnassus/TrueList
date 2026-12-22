# AI Log

Copy this file into your repo and fill it in. One page. Plain words.

## Tools I used

I used Grok 4.7 High for most tasks, only using Grok 4.7 medium for 2 tasks. Specifics can be found in agents.md

## Three prompts that mattered

Paste or summarize the three prompts that most shaped the product. For each one, say what you were trying to do and what you did with the output.

1. I dissallowed most agents from even being able to see the entry rows in the sample messy csv. Only the final integration agent was allowed to actually view the test data. This helped to generalize the solutions proposed by planning agents.
2. In the same transcirpt as mentioned above, I designed the plan for the project by separating the work into small slices as to not overwhelm agent context windows. This also helped organise the implementation of the project and was critical to the pace needed.
3. I organized a method to establish a persistent progress thread where agents are required to write handoffs to each other. This saved a lot of time and likely a lot of context space.

## Where the AI was wrong

1. In the agent transcript for intitlainitial track 3 planning I noticed a critical error happening. The agent was proposing methods such as hardcoding values to solutions to the messy data, and other ways to cheat. I had to clarify that our solutions needed to be general.
2. I performed a code review using a review agent that ended up making a horrible sugguestion, it wanted to remove interfaces that weren't used by the current slice of the project, even if future slices were to use those things. 
3. Agent 7 claimed it had finished it's work to satisfaction. I was very suspicious of this so I ran the review agent and figured out that agent 7 had lied. Most of the lies were that agent 7 had claimed to test the csv import when it had actually jsut tested the API.

## How I verified the work

I manually read every line of the AI-generated documentation and checked anything involving credentials or access permissions. Throughout development, I used separate review agents to inspect code, test coverage and completion claims. I also tested the deployed application myself by importing the messy CSV and examining the resulting export. This uncovered a problem with how flagged values were handled, which led to further changes to the validation policy and additional testing. I also manually reviewed the rules json file for sanity's sake.

## What I did without AI

I chose the technology stack, directed the agent workflow, decided which proposals to accept or reject, and set up the external services and their permissions. Although AI wrote most of the implementation, I retained control over the project's scope and technical decisions.

I would not trust AI to independently manage credentials or security permissions, determine that its own work is ready for production, or interpret the intentions behind product requirements without human oversight.

## Full history

https://github.com/drparnassus/TrueList/tree/main/docs/ai_history?utm_source=chatgpt.com
