import pandas as pd

from sklearn.model_selection import train_test_split

from sklearn.preprocessing import StandardScaler

from sklearn.svm import SVC

from sklearn.neighbors import KNeighborsClassifier

from sklearn.metrics import accuracy_score, classification_report

import joblib



# Load dataset

data = pd.read_csv("dataset/heart.csv")


print(data.head())



# Check missing values

print(data.isnull().sum())



# Split input and output

X = data.drop("target", axis=1)

y = data["target"]



# Split dataset

X_train, X_test, y_train, y_test = train_test_split(

    X,
    y,
    test_size=0.2,
    random_state=42

)



# Feature scaling

scaler = StandardScaler()


X_train = scaler.fit_transform(X_train)

X_test = scaler.transform(X_test)



# =====================
# SVM MODEL
# =====================


svm_model = SVC(kernel="linear")


svm_model.fit(
    X_train,
    y_train
)


svm_prediction = svm_model.predict(X_test)



print("SVM Accuracy:")

print(
    accuracy_score(
        y_test,
        svm_prediction
    )
)



print(
classification_report(
    y_test,
    svm_prediction
)
)



# =====================
# KNN MODEL
# =====================


knn_model = KNeighborsClassifier(
    n_neighbors=5
)


knn_model.fit(
    X_train,
    y_train
)


knn_prediction = knn_model.predict(X_test)



print("KNN Accuracy:")

print(
accuracy_score(
    y_test,
    knn_prediction
)
)



# Save best model

# Save models

joblib.dump(
    svm_model,
    "svm_model.pkl"
)

joblib.dump(
    knn_model,
    "knn_model.pkl"
)

joblib.dump(
    scaler,
    "scaler.pkl"
)

print("Models Saved Successfully")