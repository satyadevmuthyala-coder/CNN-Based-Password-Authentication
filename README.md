CNN-Based Perceptual Authentication

A graphical password authentication system that uses Convolutional Neural Networks (CNNs) for perceptual patch verification and Dynamic Noise Injection (DNI) to improve resistance against shoulder-surfing and observation-based attacks.

**Project Overview**

The system allows a user to select an image and register three perceptual points as their graphical password. During authentication, the user selects the corresponding points on the image. Instead of relying solely on exact coordinates, the system extracts image patches around the selected points and uses a trained CNN model to verify whether they correspond to the registered password regions.

Dynamic Noise Injection is incorporated during the login process to obscure visual information and make it more difficult for an observer to identify the password locations.

**Key Features**

- Image-based graphical password authentication
- Three-point perceptual password selection
- CNN-based image patch verification
- Fault tolerance for slight variations in user clicks
- Dynamic Noise Injection (DNI)
- Protection against shoulder-surfing and observation-based attacks
- Authentication performance evaluation using Accuracy, FAR, and FRR

**Technologies Used**

- Python
- TensorFlow / Keras
- OpenCV
- NumPy
- Flask
- scikit-learn
- Matplotlib

**System Workflow**

1. Registration – User selects/uploads an image and chooses three perceptual points.
2. Patch Extraction – Image patches surrounding the selected points are extracted and preprocessed.
3. CNN Training – Positive and negative patch samples are used to train the CNN.
4. Login – The user selects the registered perceptual points on the image.
5. Dynamic Noise Injection – Visual noise is applied during authentication to reduce information leakage.
6. Patch Verification – The selected patches are verified using the trained CNN.
7. Authentication Decision – Access is granted if the required patches satisfy the verification threshold.

**Objective**

The project aims to provide a more robust graphical password authentication mechanism by combining perceptual CNN-based verification with dynamic visual obfuscation, thereby improving usability and resistance to observation-based attacks.

**Evaluation**

The system can be evaluated using:

- Authentication Accuracy
- False Acceptance Rate (FAR)
- False Rejection Rate (FRR)
- Observation Attack Success Rate
- Authentication Time

**Future Scope**

Future improvements may include advanced architectures such as Siamese Networks or Vision Transformers, adaptive noise generation, larger-scale user studies, and deployment on mobile or cloud platforms.
