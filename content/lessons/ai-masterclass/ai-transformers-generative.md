# Represent sequences and learn useful interactions

## From words to representations
A basic bag-of-words representation counts vocabulary items. For documents 'red apple' and 'red car' using vocabulary [red,apple,car], count vectors are [1,1,0] and [1,0,1]. Their dot product is 1 and each length is sqrt(2), so cosine similarity is .5. These vectors share a word but lose word order and much context. The shared NLP lessons examine this foundation and its failure cases.

Modern language models usually operate on tokens, which may represent words, word fragments, punctuation or other units. A token is not necessarily a word or a fixed number of characters. A vocabulary maps tokens to IDs; an embedding maps IDs to learned vectors. Position information helps represent order. Identical-looking words can have different contextual representations after passing through the network.

## Attention as a weighted combination
A transformer uses attention to combine information across positions. In scaled dot-product attention, queries Q and keys K produce scores QKᵀ/sqrt(d_k); softmax normalises scores into weights; multiplying by values V produces weighted information. Queries, keys and values are learned projections, not literal questions, labels and answers stored in a table.

Worked two-value example: scores are log(1) and log(3). Exponentiating gives 1 and 3, so softmax weights are .25 and .75. If corresponding scalar values are 2 and 6, the weighted result is .25×2 + .75×6 = 5.

```
weights = [0.25, 0.75]
values = [2, 6]
result = 0
for i in range(2):
    result = result + weights[i] * values[i]
print(result)
```

Expected output is `5.0`. This is a small weighted-sum calculation, not a trained transformer. Attention weights are model computations; displaying them does not by itself provide a faithful explanation of every decision.

## Transformer blocks and masking
Multiple attention heads can learn different projections. A block combines attention, a feed-forward transformation, residual connections and normalisation. Decoder language models use a causal mask so a position cannot attend to future tokens during next-token prediction. Otherwise the training task could leak the answer from the future input. Encoder-style and encoder-decoder architectures use different attention arrangements for their tasks.

A usual language-model objective sums or averages negative log probabilities of the observed next tokens. Training updates parameters through backpropagation. At generation time, the model predicts a next-token distribution, selects a token and repeats with the extended context. Sampling settings influence variability; changing them does not establish factual truth. A model can generate an internally consistent answer that is unsupported by the supplied sources.

## Context, computation and practical limits
Standard full attention has a pairwise interaction cost that grows quadratically with sequence length for its attention matrix. Actual modern implementations may use optimisations or alternative attention patterns. A product's maximum context is not a guarantee that every detail will be used reliably. Retrieval, careful context selection and fresh tests can matter more than filling the entire window.

Prompting changes the input context. Retrieval brings external passages into a workflow. Fine-tuning changes learned parameters. These are different mechanisms. A long prompt does not permanently train the base model, and a provider's memory feature is a separate product behaviour to inspect.

## Generative images and other principles
A generative model represents a data distribution or a process for producing samples. A variational autoencoder uses a latent representation with a reconstruction objective and a distributional regularisation term. A GAN trains a generator and discriminator in an adversarial setup; unstable training or limited diversity can occur. Diffusion models learn a denoising process from noisy data representations, often with conditioning such as text.

A simplified forward diffusion relation is x_t = sqrt(alpha_bar)×x_0 + sqrt(1-alpha_bar)×epsilon. For x_0=2, alpha_bar=.81 and epsilon=0, x_t=1.8. This scalar example shows attenuation in one chosen noise case; it is not an image generator or a complete account of the reverse process. Actual systems need architecture, schedules, objectives, training data and substantial computation. Reading the equation does not require downloading any weights.

## Common failures
Confusing token counts with word counts, assuming attention equals human understanding, leaking future tokens, treating temperature as a factuality setting and claiming that retrieval or a master prompt has trained a model. In generated media, inspect unwanted details, text, provenance and the intended use.

## Your turn
Calculate the attention result for weights [.6,.4] and values [10,0]: 6. Explain how a causal mask changes what a token can use. Compare prompting, retrieval and fine-tuning for a frequently changing policy document. Describe one limitation of the bag-of-words example and one way a generative image could mislead an audience. Save the worked steps and critique in Notes; no large model runs here.

## References
The original Transformer paper, Microsoft Generative AI for Beginners, fast.ai and the original diffusion paper are listed in the research register. The weighted-sum, count-vector and scalar examples are original MBANI teaching calculations.

## Source register and next practice

- Vaswani et al.: https://arxiv.org/abs/1706.03762
- Ho, Jain and Abbeel: https://arxiv.org/abs/2006.11239
- Microsoft: https://github.com/microsoft/generative-ai-for-beginners

Reviewed 31 October 2026. See the AI research register for accessible supporting material and review limits. Use Prompt workshop, scenarios and external setup guides from the Academy navigation. These pages contain written teaching and do not start video playback or external AI calls.

## Inspect attention with an executable mask
The kit supplies scalar q=k=v values [1,2,3], not learned token embeddings. Row two scores [2,4], subtracts the maximum for stable exponentials, normalises to [.1192,.8808] and outputs about 1.8808. Its future-position weight is zero because the causal mask excludes position three.

Independent: compute the first row exactly, then change only the third value in a copy. Earlier causal outputs must stay unchanged. Explain the difference between a mask, attention weights, learned representations and a final generated token. A plausible continuation does not establish factual support. The numerical kit runs no language model or API.
