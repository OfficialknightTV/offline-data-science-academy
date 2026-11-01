# From one differentiable unit to an image model

## Forward computation
A neural network combines parameterised transformations and nonlinear functions. A dense layer computes z = Wx + b. An activation transforms z, for example ReLU(z) = max(0,z). Stacking only linear transformations would still produce a linear transformation; nonlinearities allow richer functions. More capacity also creates more ways to overfit or learn irrelevant patterns.

For binary classification, a sigmoid can turn a logit into a value between zero and one, but probability calibration still needs evaluation. A common binary cross-entropy loss is -[y log(p) + (1-y) log(1-p)]. Practical libraries offer numerically stable losses that combine logits with the loss calculation. Avoid applying sigmoid twice when the chosen loss already expects logits.

## Worked backpropagation through one ReLU unit
Let x=2, w=.5, b=0 and target y=3. Compute z=wx+b=1, a=ReLU(z)=1 and L=.5(a-y)²=2. The derivative of L with respect to a is a-y=-2. Because z is positive, da/dz=1. Since dz/dw=x=2, the chain rule gives dL/dw=(-2)×1×2=-4. The bias gradient is -2.

With learning rate .1, w becomes .9 and b becomes .2. The next forward pass gives z=.9×2+.2=2, activation 2 and loss .5. We have improved one synthetic example, not demonstrated generalisation.

```
x = 2
w = 0.5
b = 0
y = 3
z = w * x + b
a = max(0, z)
error = a - y
loss = 0.5 * error * error
dz = (a - y) if z > 0 else 0
grad_w = dz * x
grad_b = dz
w = w - 0.1 * grad_w
b = b - 0.1 * grad_b
print(loss)
print(grad_w)
print(round(w, 2), round(b, 2))
```

Expected output: `2.0`, `-4.0`, then `0.9 0.2`. For a negative z, this ReLU example passes zero gradient through the inactive unit. At zero, libraries use a convention for the derivative. Backpropagation efficiently applies local derivative rules through the computation graph; it is not trial-and-error guessing of every weight independently.

## A real training loop has state
In an external framework, a typical batch loop clears old gradients, computes predictions, computes loss, backpropagates and applies an optimiser step. Clearing gradients matters because many frameworks accumulate them. Separate training from evaluation mode where layers such as dropout or batch normalisation behave differently. Disabling gradient recording during evaluation saves work; it is a different operation from changing model mode.

Track training and validation losses. If training loss falls while validation loss rises, investigate overfitting, data shifts, leakage and metric choice. Use validation to choose checkpoints and hyperparameters; reserve the test set for the final assessment. Regularisation, augmentation and early stopping are tools to evaluate, not guarantees. A model that memorises a tiny dataset may still fail at a changed camera or population.

## Worked convolution
A convolutional layer reuses small filters across spatial positions. Deep-learning libraries commonly implement cross-correlation, without flipping the filter, under the name convolution. Take a 3×3 image [[1,2,3],[4,5,6],[7,8,9]] and filter [[1,0],[0,-1]]. With stride 1, no padding and no bias, the top-left result is 1-5=-4. The other three positions also give -4. Output is [[-4,-4],[-4,-4]], a 2×2 map.

For one spatial dimension, output size is floor((input + 2×padding - dilation×(kernel-1) - 1)/stride + 1). Here (3-2)/1+1 = 2. Channel and batch dimensions are additional axes. In the common PyTorch layout N,C,H,W, one grayscale image has shape [1,1,3,3]; one filter produces [1,1,2,2]. A three-channel colour image needs an appropriate input-channel dimension and filter depth.

## Annotated external verification
This PyTorch example belongs only in a separate external environment after checking the official installation selector. It downloads no pretrained model, but the framework itself can be large.

```
import torch
layer = torch.nn.Conv2d(1, 1, kernel_size=2, bias=False)
with torch.no_grad():
    layer.weight.copy_(torch.tensor([[[[1., 0.], [0., -1.]]]]))
image = torch.tensor([[[[1.,2.,3.],[4.,5.,6.],[7.,8.,9.]]]])
print(layer(image).detach().tolist())
```

Expected nested output is `[[[[-4.0, -4.0], [-4.0, -4.0]]]]`. If it differs, inspect filter orientation, tensor axes, padding, stride and bias. Do not begin with a large image dataset before understanding this check.

## Common mistakes
Confusing a forward pass with training, forgetting gradient reset, leaking test images into augmentation/tuning, mixing tensor layouts and reporting accuracy without a representative split. Training a larger model does not repair an unclear target or incorrect labels.

## Your turn
Repeat the one-unit gradient step with learning rate .05: w=.7, b=.1, next activation=1.5 and loss=1.125. Calculate all four filter positions by hand. Write an external image-experiment plan with data permission, split, baseline, small batch verification and stopping criterion. Save the calculations and plan; the Academy does not train the image model. The shared Deep Learning lessons in this module provide further bounded examples.

## References
3Blue1Brown's written backpropagation lesson, fast.ai and official PyTorch documentation are in the research register. The unit, image and filter calculations are original MBANI examples.

## Source register and next practice

- Grant Sanderson / 3Blue1Brown: https://www.3blue1brown.com/lessons/backpropagation/
- PyTorch project: https://docs.pytorch.org/docs/stable/generated/torch.nn.Conv2d.html
- PyTorch project: https://pytorch.org/get-started/locally/
- Jeremy Howard / fast.ai: https://course.fast.ai/

Reviewed 31 October 2026. See the AI research register for accessible supporting material and review limits. Use Prompt workshop, scenarios and external setup guides from the Academy navigation. These pages contain written teaching and do not start video playback or external AI calls.

## Trace and check a complete small gradient workflow
The kit's neural_attention_lab.py defines a two-hidden-unit tanh network with seven parameters. Follow input → activation → weighted output → error → derivative, then compare analytic derivatives with central finite differences before optimisation. The supplied maximum discrepancy is about 1.23e-11. At learning rate .1 over 200 updates, mean half-squared training loss falls from about .23284 to .0009338; separately reported held-out loss is about .0004598.

These executed numbers illustrate tiny synthetic mechanics, not a useful general model. Independent: change one training target, predict which derivatives depend on its error and repeat the numerical check. Try a larger learning rate and retain failed runs; executing successfully or reducing training loss alone does not establish generalisation.

The shared 2×2 kernel [[1,0],[0,-1]] over [[1,2,0],[0,1,3],[2,1,0]] produces [[0,-1],[-1,1]]. This is unflipped cross-correlation, commonly used in CNN layers. ReLU keeps only the final 1. Change the bottom-right input from 0 to 4 and calculate the affected patch before running. This is not a trained image classifier.

For later framework study: https://docs.pytorch.org/tutorials/beginner/basics/autogradqs_tutorial.html
