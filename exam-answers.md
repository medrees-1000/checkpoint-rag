# LLMs & RAG Checkpoint: Technical Exam

## Section A: Foundations

### Q1 (3 pts)

Explain the relationship between context window, tokens, and cost. Why does chunking strategy materially impact both retrieval quality AND inference cost? Use specific numbers from a model you have actually used.

**Answer:**
The context window is how many tokens a model can hold. For example, a model nowadays can hold 1 million tokens, so it's called a 1 million context window. A token could be a word or character; it depends on how the model tokenize the corpus, and the cost is per token depending on the model. Some model are expensive, some are cheaper. It's calculated using per million token input / output. Input has different price than output most time. How do you chunk decides which info is kept in what chunk, and how big the chunk can be is how many tokens it will be.
For example, if the chunk is too small, the top 5 chunks will hold really less relevant info and the cost will be less since less tokens. Let's say 5 chunks of 100 tokens each, but quality is bad. Equally bad is big chunks where it stuffs the context window with everything and can have noise and be expensive since the model has to process lots of data now.
Here are some of the number I used for my project from the model I used:
model = gpt-6-luna  |  context window = about 1.05M | 0.10 per million in and 0.50 out
One last thing: a token doesn't have to be a character.



### Q2 (3 pts)

Compare temperature, top_p, and top_k. When would you use each, and why might you set temperature=0 in a production RAG system? When would temperature=0 be the wrong call?

**Answer:**
I will explain each in one two sentences. I can go deeper but I will say it simpler.
1) Temperature: it's the randomness of a model, like how unpredictable do you want his output to be. The higher the temp, the more random its answer will be each time. The lower or zero it is, it will generate the same answer again and again. Example: if you give it three choices, let's say burger, pizza, hotdog, if the temp is high it will say pizza sometimes, sometimes burger, new answer every time. If the temp is zero it will only say one of them every time, example pizza again and again.
2) Top_k: say the model predicts top 10 outputs, and our top k is set to 5. It takes the top 5 with the highest prob score, which is distributed among those 10 and ranges from 0-1. It takes the top 5 and makes the other 5 zero and redistributes the prob score among those 5 ranging between 0-1.
3) Top_p: now top p follows on top K. Once you have those top 5, top p chooses the ones that accumulate to the total of top_p and then drops the ones after. Examples: top_k = [0.50, 0.30, 0.15, 0.03, 0.02] and top p = 0.70, it will take the first highest, which is 0.50. Now it's less than top_p, so it will add the next one, which is 0.30, so now it's 0.80 the first two, so it's greater than 0.70, and now the other three gets dropped and only those two are chosen.

We may set the temp to 0 in RAG system if we want predictable outcomes every time. Let's say it's a system RAG for a University and you want the model to give the same answer to the question about president's email every time instead of different random ones.
Say the RAG system is asked about a restaurant recommendation and the RAG system job is information about the city attraction. If the model returns only same location and same restaurant it won't be good, so we raise the temp to generate different location every time. This was an example, the idea is if you want to give more freedom to the model.



## Section B: Provider Judgment

### Q3 (4 pts)

You're building an internal HR document Q&A system for a 5,000-person healthcare company. Compare OpenAI GPT-(recent), Claude Sonnet, and self-hosted Llama 3 across (a) cost at scale, (b) data privacy and compliance, (c) latency, (d) accuracy on long-context retrieval. Pick one. Defend the choice in 4–6 sentences.

**Answer:**
After looking through all the info I will got with OpenAI GPT Luna, and here is my justification for each point:
a) Cost: if we even ask 2-3 million questions a month, Luna will cost only 400 dollar. Let's say even 5 million, we still looking at max 800 dollars for the API bill, while a self hosted or Claude Sonnet will cost of upwards 5000.
b) Data privacy and compliance: while self hosted is the best in this category, but HR docs first of all isn't a private patient info. Second, after looking at OpenAI policy, it doesn't use it to train its models on it, and you can enter some sort of agreement which is called BAA.
c) Latency: while Anthropic and OpenAI model takes mere seconds per 100s of tokens, for self hosted you have to take into account model size, GPU cost, and things which can be expensive.
d) Accuracy on long-context retrieval: self hosted is the worst in this one. OpenAI has a great context window so it will have better accuracy on long retrieval. While again, accuracy is not always on the context window, but with a smaller context window we can run out of context window with bigger chunks. Anthropic has also big window context but expensive. 



### Q4 (2 pts)

Give two specific scenarios where fine-tuning Llama 3 is the correct choice over prompt engineering with GPT-(recent). What is the use case, what does the training data look like, and what does success measurement look like?

**Answer:**
1) Where you have million of question each day and the inference cost goes beyond that of self hosting model, and also the questions are specific to your production env or company such as labeling something.
2) Where the data is confidential like hospital patient data.

The training data looks like this:
input = you will get patient data, example: date, condition, etc.
output = high risk patient or low risk patient
The success would be measured on recall and precision against a same prompt on GPT on same test.





## Section C: RAG Architecture

### Q5 (3 pts)

You have 50,000 PDFs of insurance policies, each 30–100 pages, with tables, headers, footers, and inline citations. Walk through your chunking strategy: chunk size, overlap, how you handle tables, what metadata you attach. Justify each decision.

**Answer:**
I will use Unstructured hi-res to extract tables and keep them as Markdown, and generate a summary for them. Tables stay intact, the summary gets embedded, and the raw table gets passed. If the table gets too big, we have to slice it based on the page number.

We don't strip the top and bottom, since we need it, and I won't remove the inline citation as it can be used for keyword search. I will attach metadata which includes doc_id, plus headings, section, citation, and page number start and ending.

I will group by headings, keep small-token sections as one chunk, and split big ones on sentences or paragraphs, and it never gets sliced on a table. I will use overlap if I split a big section into small tokens, otherwise small chunks stay as one like we discussed for chunking already, and it will overlap about 100 tokens. Overlap hurts when it is duplicating or retrieving irrelevant chunks, and we never overlap on tables since they stay together.

Then check some of them to make sure there are no inconsistencies, and also that queue and earlier method of changing only new and updated ones remain.



### Q6 (2 pts)

Explain hybrid search (BM25 + semantic). When does it meaningfully outperform pure vector search? Give a concrete example with the kind of query that would fail under pure vector retrieval but succeed under hybrid.

**Answer:**
Hybrid search is a combination of keyword search and vector search. You can tune it to favour one or the other, usually they are even.
It outperforms pure vector search when the query has key words in it which the pure vector search might miss. Example:
"What happened in HX 1267?" Semantic or vector search would completely miss it, but hybrid, since it has the keyword, can catch it.


### Q7 (2 pts)

What is reranking, and why do production RAG systems often add a reranker even when retrieval looks 'good enough' on top-5 metrics? Name a specific reranker you would use and explain when you would reach for it.

**Answer:**
Reranking is when you extract a lot of retrievers first, for example 20, and then rerank those 20 to get the top 5. That is called a reranker.
Production RAG uses it because sometimes relevant chunks be ranked low on the first retrieval, like 11th, and then on reranking be in the top 5. Without it we will miss it. 
I would myself use MiniLM Cross-encoder because it's free and accurate while slow. I would reach for it if I see that chunks are being retrieved but ranked low due to duplicates or noise.


### Q8 (3 pts)

Compare vector RAG vs Graph RAG. Describe a use case where Graph RAG meaningfully outperforms vector RAG and explain the underlying reason. Not just 'it has relationships' but specifically what kind of query benefits from a traversal that embeddings cannot answer.

**Answer:**
Vector RAG struggles with reasoning queries while graph excels. Example: Who developed the theory of relativity? A vector RAG will struggle since it requires reasoning instead of pure relationship. Graph RAG overcomes this with graph structure data, like nodes are entities, edges are relationship between the nodes, and labels are attributes. For the same example, a knowledge graph would say Einstein ------ developed ---- the theory of relativity. The query uses NLP technique called NER. It uses BFS or DFS to traverse the graph and explore the graph to locate relevant nodes and edges. this ofc was an example of how it works below is a case where it can help 




## Section D: Evaluation & Production

### Q9 (3 pts)

Define faithfulness, answer relevance, and context precision in RAG evaluation. For each, give one concrete failure mode you have seen (or could see) in your build from Part 1. How would you collect a ground-truth set if you didn't have one provided?

**Answer:**
Faithfulness is when a model answers only based on what's in the retrieved chunk, nothing less nothing more, and how much answer is relevant to the query is called answer relevance, and context precision means the most relevant chunk is on which top 5 number, the higher the better context precision score and vice versa.
For faithfulness, a chunk I retrieved had no refund for an answer to a customer being charged twice, the model said Yes, duplicate charges are refunded, which is not faithful but correct answer.
I will have a model make a ground truth set from the corpus.


### Q10 (3 pts)

List 3 production failure modes for a deployed RAG system and how you would detect each in monitoring. Be specific about the signal, not 'monitor accuracy' but what metric, what threshold, what alert.

**Answer:**
1) The right chunk never gets retrieved, retrieval
2) Right chunk but wrong answer, generation
3) No document has the answer, corpus

1) The signal is thumbs up and down, threshold is 3 thumbs down. When it crosses that, we can pop a complaint box and the customer can submit the complaint and we check the retrieval.
2) Same as above.
3) The signal is fast answers like 2 seconds. If it does this for 10 times same questions, a human has to review and add the answer.



### Q11 (2 pts)

Your RAG chatbot is hallucinating on questions where the answer genuinely is not in the corpus. Walk through your debugging process step by step. What do you check first, second, third? What is the fix when the issue is the model 'helping' instead of admitting uncertainty?

**Answer:**
query → search → chunks → prompt → model → answer  
We have this workflow, let's say. We will inspect each step: is the query relevant, what is getting searched, which chunks getting returned, what is the prompt instructed to do, what did the model generate, what is the actual answer, and then we add it if the issue is model helping.
If the issue is model helping, which means it has no relevant chunks but still generates, then we need stronger guardrail to admit to nothing. 

