# INTRODUCTION TO DEEP LEARNING

Deep learning is a subset of machine learning that focuses on neural networks with many layers, known as deep neural networks. Multiple perceptrons are stacked together to form a layer, and multiple layers are stacked to form a deep neural network. This architecture allows the network to learn complex representations of data, making it highly effective for tasks such as image recognition, natural language processing, and speech recognition.

One of the key advantages of deep learning is its ability to automatically extract features from raw data, reducing the need for manual feature engineering. This capability has led to significant advancements in various fields, including computer vision, natural language understanding, and autonomous systems. However, deep learning models often require large amounts of labeled data and substantial computational resources for training.
Despite these challenges, deep learning continues to be a driving force behind many state-of-the-art AI systems, pushing the boundaries of what machines can achieve in understanding and interacting with the world.

## What exactly happens in each layer of a deep neural network?

In a deep neural network, each layer performs a series of computations on the input data it receives. The process typically involves the following steps:

1. **Linear Transformation**: Each neuron in the layer computes a weighted sum of its inputs, often adding a bias term(it is the measure when the i/p is zero). Mathematically, this can be represented as \( z = W * x + b \), where \( W \) is the weight matrix, \( x \) is the input value, and \( b \) is the bias vector.

2. **Non-linear Activation**: The result of the linear transformation is passed through a non-linear activation function, such as ReLU (Rectified Linear Unit), Sigmoid, or Tanh. This non-linearity allows the network to model complex relationships in the data.

3. **Output Propagation**: The activated outputs are then passed to the next layer in the network, where the process repeats(again, on the output of the previous layer, the weights are assigned and the linear transformation and activation steps are applied for each neuron in that layer, and this continues until the final layer). In the final layer, the output is typically transformed to match the desired format, such as class probabilities for classification tasks or continuous values for regression tasks.
![alt text](image.png)

## ACTIVATION FUNCTIONS

Activation functions introduce non-linearity into the network, enabling it to learn complex patterns. Some commonly used activation functions include:

1. **ReLU (Rectified Linear Unit)**: \( f(x) = \max(0, x) \). It is widely used due to its simplicity and effectiveness in mitigating the vanishing gradient problem.

2. **Sigmoid**: \( f(x) = \frac{1}{1 + e^{-x}} \). It maps input values to the range (0, 1), making it suitable for binary classification tasks. If the o/p > 0.5 the predicted class is 1, otherwise it is 0.

3. **Tanh (Hyperbolic Tangent)**: \( f(x) = \tanh(x) = \frac{e^x - e^{-x}}{e^x + e^{-x}} \). It maps input values to the range (-1, 1) and is often used in hidden layers.

4. **Leaky ReLU**: \( f(x) = \max(0.01x, x) \). It addresses the "dying ReLU" problem by allowing a small gradient when the input is negative.

**Forward Propagation** : The entire process of linear transformation followed by non-linear activation is what allows neural networks to learn and approximate complex functions. This is known as Forward Propagation.

**Loss Function** : The basic loss function is y-yPred, where y is the true label and yPred is the predicted output from the network. In practice, more sophisticated loss functions are used depending on the task, such as Mean Squared Error (MSE) for regression or Cross-Entropy Loss for classification. The loss function should be as close to 0 as possible, indicating that the network's predictions are accurate.

**Backward Propagation** : After computing the loss, the network updates its weights and biases to minimize the loss. This is done using Backward Propagation. This updation is taken care by Optimizers, which adjust the parameters based on the gradients computed during backpropagation to reduce the loss effectively. 

**Optimizer** : Optimizers are algorithms used to update the weights and biases of the network during training to minimize the loss function. Common optimizers include *Stochastic Gradient Descent (SGD), Adam, and RMSprop*. They play a crucial role in ensuring efficient and effective learning by adjusting the parameters based on the computed gradients.

![alt text](image-1.png)
![alt text](image-2.png)

## Weight Updation Formula:
![alt text](image-4.png)
Why -ve slope, because the right side of the tangent line is pointing downwards, indicating that the gradient is negative. This negative gradient indicates that the new weights should be greater than the current weights to move in the direction that minimizes the loss i,e to reach global minimum.

![alt text](image-6.png)
Why +ve slope, because the right side of the tangent line is pointing upwards, indicating that the gradient is positive. This positive gradient indicates that the new weights should be less than the current weights to move in the direction that minimizes the loss i,e to reach global minimum.

**Learning Rate**: The learning rate is a hyperparameter that controls the step size at which the network's weights are updated during training. A higher learning rate can speed up training but may overshoot the optimal solution, while a lower learning rate ensures more precise updates but may slow down convergence. Choosing an appropriate learning rate is crucial for effective training of neural networks. So it is better to have a minimum learning rate that allows steady progress without causing instability in the training process.Eg: 0.001.

**Chain Rule**: The chain rule is a fundamental concept in calculus used to compute the derivative of a composite function. In the context of neural networks, it is used during backpropagation to calculate the gradients of the loss function with respect to each weight and bias in the network. By applying the chain rule, we can efficiently propagate the error backward through the network and update the parameters to minimize the loss.
![alt text](image-7.png)
![alt text](image-8.png)
Here, Derivative of loss is dependent on O2, O2 is dependent on O1 and O1 is dependent on w1(old weight).This chain of Distribution always starts with derivative of loss and ends with the derivative of the respective old weight, for which new weights are being calculated.

![alt text](image-10.png)
![alt text](image-11.png)
Here, there are sum of two learning rates, because, there are two routes available.

The bias updation formula is similar to the weight updation formula, where weights old and new are replaced with bias old and bias new respectively.

## VANISHING GRADIENT PROBLEM

![alt text](image-12.png)   ![alt text](image-13.png)