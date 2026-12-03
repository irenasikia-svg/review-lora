# 讲稿：Beyond Star Ratings（8 分钟版）

Han Daiyuan：第 1–6 页，约 5:05。Li Mingtai：第 7–9 页，约 2:45。全程约 7:50。

每页先是整段英文，再是整段中文。问答准备在最后（每题标了主答人）；完整的 22 题见 qa_prep.md。

## 第一部分：Han Daiyuan（第 1–6 页，约 5:05）

### 第 1 页 · Beyond Star Ratings（约 0:30）

Good morning. We are Han Daiyuan and Li Mingtai, and our project is Beyond Star Ratings. A star rating tells a shop whether a customer is happy, but not why. This one hotel review has three signals: a good location, a noisy room, and a slow check-in. Our model finds them automatically.

> 大家早上好。我们是 Han Daiyuan 和 Li Mingtai，我们的项目叫 Beyond Star Ratings。星级评分能告诉商家顾客满不满意，却说不出原因。比如这一条酒店评论里就有三个信号：位置好、房间吵、入住慢。我们的模型能自动把它们找出来。

### 第 2 页 · One review in, one countable record out（约 0:35）

For that review, our model writes this record. It gives the overall sentiment. Then, for each aspect, it gives the customer's own words, and whether they are positive or negative. Every aspect must come from this fixed list of sixteen. Because the names are fixed, a program can count them, for example, how many complaints this month are about logistics.

> 对这条评论，模型会输出这样一条记录：先给出整体情感，然后对每个方面，给出顾客的原话，以及是好评还是差评。每个方面都必须来自这张固定的 16 项清单。名称固定了，程序就能统计，比如这个月有多少差评是关于物流的。

### 第 3 页 · Messy data, cleaned and labelled（约 0:50）

We used 62,774 real Chinese shopping reviews from ten categories, and the data is messy. One copy-pasted template appears twenty-three times. There are also duplicates, invisible characters, and very long rants. After cleaning, we sampled 2,425 reviews, balanced by category and sentiment. A thirty-billion-parameter teacher model labelled them, using our written guideline. Our first guideline had twelve overlapping aspects. Clearer rules with sixteen aspects cut the teacher's errors from forty to fifteen. A quality filter then removed doubtful labels, which left 2,228 reviews.

> 我们用了 62,774 条真实的中文网购评论，来自十个类目，数据很脏。有一条复制粘贴的模板出现了 23 次，还有重复评论、看不见的字符和特别长的抱怨。清洗之后，我们按类目和好差评均衡地抽了 2,425 条，由一个 300 亿参数的老师模型按照我们写的标注规则来标注。第一版规则有 12 个互相重叠的方面。改成 16 个方面、把规则写清楚之后，老师模型的错误从 40 个降到 15 个。最后用质量过滤去掉可疑的标注，剩下 2,228 条。

### 第 4 页 · A 30B teacher labels, a 1.7B student learns（约 0:50）

Here is the whole system, and it all runs on one Apple laptop. The teacher labels, the filter checks, and we split the data into training, validation, and test sets. The student is a 1.7-billion-parameter Qwen model with LoRA. We trained ten versions and chose the best one on validation data only. That one 70-megabyte adapter is used three times: on the test set, on 100 new reviews that we labelled ourselves, and in the live demo.

> 这是整个系统，全部在一台苹果笔记本上运行。老师模型负责标注，过滤器负责把关，然后我们把数据分成训练集、验证集和测试集。学生模型是 17 亿参数的 Qwen，用 LoRA 微调。我们训练了十个版本，只用验证集挑出最好的一个。这一个 70 MB 的适配器用在三个地方：测试集、我们自己标注的 100 条新评论，以及现场演示。

### 第 5 页 · LoRA: train 1% of the weights（约 0:40）

How can a laptop train the student? Training all 1.7 billion weights would not fit. LoRA freezes the original weights, W-zero, and adds two small matrices, A and B. Only these two are trained. That is about one percent of the weights, a 70-megabyte file, and about an hour and a half of training. Now let me show you what it can do.

> 一台笔记本怎么训练学生模型？17 亿个权重全部训练是放不下的。LoRA 把原来的权重 W0 冻结，在旁边加两个小矩阵 A 和 B，只训练这两个。这只占全部权重的 1% 左右，是一个 70 MB 的文件，训练大约一个半小时。下面我来现场演示它能做什么。

### 第 6 页 · Demo（约 1:40）

This is our demo page, and this is Dot, our guide. Every answer here was recorded from the real model on this laptop, so the page works anywhere, even offline. I click a review: the fruit is great and cheap. The same model answers twice. Without our adapter, it invents its own aspect, flavour, which is not on our list, so a program cannot use the answer. With the adapter, we get Taste and Price, both positive, and each opinion is marked in the review. Further down is what a shop owner would see: 150 hotel reviews in one report. The summary on top says location gets the best ratings, and rooms and service draw the most complaints. The link is on the slide, so you can open it on your phone. Next, Li Mingtai will show how we tuned it and how well it works.

> 这是我们的演示网页，这位是讲解员 Dot。这里的每个回答都是真实模型在这台笔记本上事先录下的，所以网页在哪里都能打开，没网也行。我点一条评论：顾客说水果很好、又便宜。同一个模型回答两次。不带适配器时，它自己编了一个方面叫“味道”，不在我们的清单里，所以程序没法用这个回答。带上适配器，得到的是口味和价格，都是好评，每个观点都在原文里标了出来。再往下是店主会看到的东西：150 条酒店评论汇成一份报告。最上面的总结说，位置的评价最好，房间和服务的差评最多。链接就在幻灯片上，大家可以用手机打开。接下来由 Li Mingtai 介绍我们怎么调参，以及效果怎么样。

## 第二部分：Li Mingtai（第 7–9 页，约 2:45）

### 第 7 页 · Tuning: the learning rate matters most（约 1:00）

Thank you, Han. We tuned the model one setting at a time, using only the validation set. First, how much is just luck? With a different random seed, the score moves by about 0.02. So we only trust bigger gaps. Three findings. One: the learning rate matters most. 5e-5 gave the best score, 0.793, and all three of its seeds beat the default. Two: a bigger rank is not better. Rank 32 dropped to 0.697, because in MLX a bigger rank also means a bigger update. Fixing the scale brought it back. Three: training only the top eight layers takes half the time, with similar quality.

> 谢谢 Han。我们每次只改一个设置来调参，而且只看验证集。先看运气的影响有多大：换一个随机种子，分数会变动大约 0.02，所以我们只相信比这更大的差距。三个发现。第一，学习率最重要。5e-5 得分最高，是 0.793，而且它的三个种子都超过了默认配置。第二，rank 越大不一定越好。rank 32 掉到了 0.697，因为在 MLX 里 rank 变大，更新幅度也跟着变大。把缩放系数调回来，分数就恢复了。第三，只训练最上面 8 层，时间减半，效果差不多。

### 第 8 页 · Near-teacher quality, a fifth of the memory（约 0:50）

Here are the results. On 262 test reviews, the base model scores 0.51. LoRA with default settings scores 0.73, and the tuned model 0.80, averaged over three seeds. Almost every output is now valid JSON. On the right is a harder test: 100 new reviews that Han and I labelled ourselves. Our student scores 0.70, and the thirty-billion-parameter teacher 0.69. Statistically, they are the same. But the student needs about a fifth of the memory, and it is almost twice as fast. Just giving the base model examples only reaches 0.59.

> 这是结果。在 262 条测试评论上，原始模型得分 0.51，默认设置的 LoRA 是 0.73，调参后的模型是 0.80，这是三个种子的平均。现在几乎每条输出都是合格的 JSON。右边是更难的测试：我和 Han 自己标注的 100 条新评论。学生模型得分 0.70，300 亿参数的老师模型是 0.69，统计上没有差别。但学生模型只需要大约五分之一的内存，速度快将近一倍。只给原始模型看几个示例，最多只能到 0.59。

### 第 9 页 · What we learned（约 0:55）

We hit a few problems. In the second epoch the model started to memorise, so we always keep the checkpoint with the best validation loss. Running the teacher and the demo together ran out of memory, so we run one job at a time. And our long prompt made inference slower. To sum up: a small model, fine-tuned on one laptop, scores about the same as its big teacher on human labels, with a fifth of the memory. Our main lesson is that clean data matters more than model size. Thank you. We are happy to take your questions.

> 我们也遇到了一些问题。第二轮训练时模型开始死记硬背，所以我们总是保留验证损失最低的那个检查点。老师模型和演示同时运行会内存不足，所以我们一次只跑一个任务。另外，较长的提示词也让推理变慢了。总结一下：一个在笔记本上微调的小模型，在人工标注上的得分和它的大老师差不多，内存只要五分之一。我们最大的体会是，干净的数据比模型大小更重要。谢谢大家，欢迎提问。

## 问答准备

### Q1（主答：Han Daiyuan）

**Q:** Your training labels come from another model. Isn't the student just copying the teacher's mistakes?

**A:** Partly, yes. That is the main limit of distillation. We reduced it in two ways. A quality filter removed labels that contradicted the human star rating, 182 of 2,425. And we tested on 100 reviews labelled by us, not by the teacher. There, the student is statistically the same as the teacher, so it did not pick up noticeably more errors.

> **问：** 训练标签来自另一个模型，学生模型不就是在照搬老师的错误吗？
>
> **答：** 部分是的，这是蒸馏的主要局限。我们用两种方法降低影响。一是质量过滤，去掉和人工星级矛盾的标注，2,425 条里去掉了 182 条。二是在我们自己标注、而不是老师标注的 100 条评论上测试。在那里，学生和老师统计上没有差别，说明它没有多学到明显的错误。

### Q2（主答：Han Daiyuan）

**Q:** Your two annotators agreed at only 0.644. Are the human labels reliable?

**A:** That number shows that some aspects are hard to tell apart, for example whether "the colour runs after washing" is about build quality or performance. So we discussed every disagreement and agreed on final labels. On the same 20 reviews, the student agrees with us at 0.66 and the teacher at 0.69. With only 20 reviews we do not claim the models reach human level, only that both are far above the base model.

> **问：** 你们两个标注者的一致性只有 0.644，人工标注可靠吗？
>
> **答：** 这个数字说明有些方面本来就难区分，比如“洗了掉色”算做工还是使用效果。所以我们逐条讨论了分歧，商定了最终标注。在同样的 20 条上，学生模型和我们的一致性是 0.66，老师是 0.69。只有 20 条样本，所以我们不说模型达到了人类水平，只说两者都远高于原始模型。

### Q3（主答：Han Daiyuan）

**Q:** What is LoRA, in one sentence?

**A:** LoRA keeps the original weights frozen and learns a small low-rank update beside them, so we train only 17 million of 1.7 billion parameters, about one percent.

> **问：** 用一句话解释 LoRA？
>
> **答：** LoRA 保持原有权重不变，在旁边学习一个很小的低秩更新，所以 17 亿参数里我们只训练了 1,700 万个，大约 1%。

### Q4（主答：Han Daiyuan）

**Q:** Is the demo live? How do we know the answers are real?

**A:** The page replays answers that the real model gave on my laptop. We recorded them with a script, and the page shows them exactly as the model wrote them, including the base model's invalid outputs. We use the recorded page on stage because it cannot crash. The live app with the same model is in our code, and we can run it after class.

> **问：** 演示是实时的吗？怎么知道这些回答是真的？
>
> **答：** 网页回放的是真实模型在我笔记本上给出的回答。我们用脚本把它们录下来，网页原样显示模型写的内容，包括原始模型那些不合格的输出。上台用录好的网页，是因为它不会出故障。用同一个模型的实时版本在我们的代码里，课后可以现场跑给大家看。

### Q5（主答：Li Mingtai）

**Q:** How do you know the differences between settings are not just random?

**A:** We trained the default setting twice and the final setting three times, with different random seeds. Chance alone moved the score by up to about 0.02, so we treat smaller gaps as ties. The learning-rate result is bigger than that: all three seeds of 5e-5 beat both seeds of the default.

> **问：** 你们怎么知道不同设置之间的差别不是随机造成的？
>
> **答：** 我们用不同的随机种子，把默认设置训练了两次、最终设置训练了三次。光是随机性就能让分数变动约 0.02，所以比这小的差距我们都当作打平。学习率的效果比这大：5e-5 的三个种子都超过了默认设置的两个种子。

### Q6（主答：Li Mingtai）

**Q:** Why did the learning rate 2e-4 fail?

**A:** The steps were too big from the start. We used a constant learning rate with no warm-up, and MLX also multiplies the update by a fixed scale of 20. Within 40 steps the validation loss jumped from 2.6 to 7.1, and the model only printed repeated punctuation. A warm-up might help, but we did not test it. Halving the rate to 5e-5 gave our best result instead.

> **问：** 为什么学习率 2e-4 会训练失败？
>
> **答：** 一开始步子就太大了。我们用的是恒定学习率、没有预热，而且 MLX 还会把更新乘上固定的系数 20。40 步之内验证损失从 2.6 跳到 7.1，模型只会输出重复的标点。加预热也许有用，但我们没有测试。我们改为把学习率减半到 5e-5，反而得到了最好的结果。

### Q7（主答：Li Mingtai）

**Q:** How does the demo show both models without loading two models?

**A:** LoRA's output is the original output plus a small extra term. If we set its scale to zero, the adapter is switched off, and the same model in memory behaves exactly like the base model. We switch it for each request, so we only need memory for one model.

> **问：** 演示里怎么不加载两个模型就能同时展示两种结果？
>
> **答：** LoRA 的输出等于原来的输出再加上一个小的额外项。把它的系数设成 0，适配器就关掉了，内存里同一个模型就和原始模型完全一样。我们每个请求切换一次，所以只需要一个模型的内存。
