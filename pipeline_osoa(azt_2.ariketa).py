import pandas as pd

from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, RobustScaler, MinMaxScaler
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.neighbors import KNeighborsClassifier


hutsegiteak = pd.read_csv("hutsegiteak.csv")
X = hutsegiteak.drop(columns=["hutsegitea"])
y = hutsegiteak["hutsegitea"]

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)


pipe = Pipeline([
    ("imputer", SimpleImputer(strategy="mean")),
    ("scaler", StandardScaler()),
    ("cls", LogisticRegression())
])

common_param_grid ={
    "imputer__strategy": ["mean", "median", "most_frequent"],
    "scaler": [StandardScaler(), RobustScaler(), MinMaxScaler() ,None]
}

param_grids = [
    { **common_param_grid, "cls": [LogisticRegression()], "cls__C": [0.1, 1, 3, 10] },
    { **common_param_grid, "cls": [DecisionTreeClassifier()], "cls__max_depth": [None, 5, 10, 15] },
    { **common_param_grid, "cls": [KNeighborsClassifier()], "cls__n_neighbors": [3, 5, 7, 9] },
]

param_grids = [
    { 
        "imputer__strategy": ["mean", "median", "most_frequent"],
        "scaler": [StandardScaler(), RobustScaler(), MinMaxScaler() ,None],
        "cls": [LogisticRegression()], 
        "cls__C": [0.1, 1, 3, 10] 
    },
    {
        "imputer__strategy": ["mean", "median", "most_frequent"],
        "scaler": [StandardScaler(), RobustScaler(), MinMaxScaler() ,None],
        "cls": [DecisionTreeClassifier()], 
        "cls__max_depth": [None, 5, 10, 15] 
    },
    { 
        "imputer__strategy": ["mean", "median", "most_frequent"],
        "scaler": [StandardScaler(), RobustScaler(), MinMaxScaler() ,None], 
        "cls": [KNeighborsClassifier()], 
        "cls__n_neighbors": [3, 5, 7, 9] 
    },
]

grid_search = GridSearchCV(pipe, 
                           param_grids, 
                           cv=5, 
                           scoring="roc_auc") #f1

grid_search.fit(X_train, y_train)

print(grid_search.best_params_)
print(grid_search.best_score_)

model = grid_search.best_estimator_

from sklearn.model_selection import cross_validate

scores = cross_validate(model, X_train, y_train, cv=5, scoring=["accuracy", "precision", "recall", "f1"])
print(pd.DataFrame(scores).mean().round(3))


atalas = 0.11

from sklearn.model_selection import FixedThresholdClassifier

model_t = FixedThresholdClassifier(model, threshold=atalas, response_method="predict_proba")

scores = cross_validate(model_t, X_train, y_train, cv=5, scoring=["accuracy", "precision", "recall", "f1"])
print(pd.DataFrame(scores).mean().round(3))


