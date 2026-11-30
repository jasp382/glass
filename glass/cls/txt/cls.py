"""
Text Classification
"""

from __future__ import annotations

import pandas as pd
import numpy  as np
from glass.cls.txt import txt_to_num_representation

def model_selection(dataFile: str, refCol: str, dataCol: str, outTbl: str, lang: str = 'english', CV: int = 5) -> str:
    """
    Compare text classifiers (Logistic Regression, Multinomial NB, Linear SVM,
    Random Forest) with cross-validation.

    Parameters
    ----------
    dataFile : str
        Table with labelled texts.
    refCol : str
        Class column.
    dataCol : str
        Text column.
    outTbl : str
        Output table with the mean accuracy per model.
    lang : str, default 'english'
        Stop-words language.
    CV : int, default 5
        Number of folds.

    Returns
    -------
    str
        ``outTbl``.
    """
    
    import os
    from glass.pys.oss                   import fprop
    from glass.rd                        import tbl_to_obj
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model            import LogisticRegression
    from sklearn.ensemble                import RandomForestClassifier
    from sklearn.svm                     import LinearSVC
    from sklearn.naive_bayes             import MultinomialNB
    from sklearn.model_selection         import cross_val_score
    from glass.wt                        import obj_to_tbl
    
    # Data to DataFrame
    trainDf = tbl_to_obj(dataFile)
    
    # Just in case, delete rows with NULL refCol and NULL dataCol
    trainDf = trainDf[pd.notnull(trainDf[dataCol])]
    trainDf = trainDf[pd.notnull(trainDf[refCol])]
    
    # Ref col to integers
    trainDf['ref_id'] = trainDf[refCol].factorize()[0]
    
    # Text to numbers
    features = txt_to_num_representation(trainDf, dataCol, lang)
    
    labels = trainDf.ref_id
    
    """ Test Models """
    models = [
        RandomForestClassifier(n_estimators=200, max_depth=3, random_state=0),
        LinearSVC(),
        MultinomialNB(),
        LogisticRegression(random_state=0)
    ]
    
    cv_df = pd.DataFrame(index=range(CV * len(models)))
    entries = []
    
    for model in models:
        m_name = model.__class__.__name__
        accuracies = cross_val_score(
            model, features, labels, scoring='accuracy', cv=CV
        )
        
        for fold_idx, accuracy in enumerate(accuracies):
            entries.append((m_name, fold_idx, accuracy))
    
    # Create and Export evaluation table
    cv_df = pd.DataFrame(
        entries, columns=['model_name', 'fold_idx', 'accuracy'])
    cv_df_gp = pd.DataFrame(cv_df.groupby('model_name').accuracy.mean())
    cv_df_gp.reset_index(inplace=True)
    
    # Export Graphic
    import seaborn as sns
        
    a = sns.boxplot(x='model_name', y='accuracy', data=cv_df)
        
    b = sns.stripplot(
        x='model_name', y='accuracy', data=cv_df,
        size=10, jitter=True, edgecolor="gray", linewidth=2)
        
    fig = b.get_figure()
    fig.savefig(os.path.join(
        os.path.dirname(outTbl), fprop(outTbl, 'fn') + '.png'
    ))
    
    return obj_to_tbl(cv_df_gp, outTbl)


def text_prediction(trainData: str, classData: str, trainRefCol: str, trainClsCol: str, clsDataCol: str,
                    outfile: str, method: str = 'NaiveBayes', lang: str = 'english') -> str:
    """
    Train a text classifier and classify another table.

    Parameters
    ----------
    trainData : str
        Training table.
    classData : str
        Table to classify.
    trainRefCol : str
        Class column of the training table.
    trainClsCol : str
        Text column of the training table.
    clsDataCol : str
        Text column of the table to classify.
    outfile : str
        Output table.
    method : str, default 'NaiveBayes'
        ``'NaiveBayes'``, ``'LinearSupportVectorMachine'``, ``'RandomForest'``
        or ``'LogisticRegression'``.
    lang : str, default 'english'
        Stop-words language.

    Returns
    -------
    str
        ``outfile``.
    """
    
    import pandas as pd
    from glass.rd import tbl_to_obj
    from glass.wt import obj_to_tbl
    
    # Data to Dataframe
    trainDf = tbl_to_obj(trainData) if type(trainData) != pd.DataFrame else  trainData
    classDf = tbl_to_obj(classData) if type(classData) != pd.DataFrame else classData
    
    # Just in case, delete rows with NULL refCol and NULL dataCol
    trainDf = trainDf[pd.notnull(trainDf[trainClsCol])]
    trainDf = trainDf[pd.notnull(trainDf[trainRefCol])]
    classDf = classDf[pd.notnull(classDf[clsDataCol])]
    
    if method == 'NaiveBayes':
        from sklearn.naive_bayes             import MultinomialNB
        from sklearn.feature_extraction.text import CountVectorizer
        from sklearn.feature_extraction.text import TfidfTransformer
        
        """" Train Model """
        # X train is trainClsCol
        # Y train is trainRefCol
        x_train, y_train = trainDf[trainClsCol], trainDf[trainRefCol]
    
        count_vect = CountVectorizer()
    
        X_train_counts = count_vect.fit_transform(x_train)
    
        tfidf_transformer = TfidfTransformer()
    
        X_train_tfidf = tfidf_transformer.fit_transform(X_train_counts)
    
        clf = MultinomialNB().fit(X_train_tfidf, y_train)
    
        """ Predict """
        result = clf.predict(count_vect.transform(classDf[clsDataCol]))
    
        classDf['classification'] = result
    
    elif method == 'LinearSupportVectorMachine':
        from sklearn.svm import LinearSVC
        
        # Get features and Labels
        trainDf['ref_id'] = trainDf[trainRefCol].factorize()[0]
        labels = trainDf.ref_id
        
        features, tvect = txt_to_num_representation(
            trainDf, trainClsCol, __lang=lang, returnTfiDf=True)
        
        featTst = tvect.transform(classDf[clsDataCol])
        
        """ Train model """
        model = LinearSVC()
        
        model.fit(features, labels)
        
        y_pred = model.predict(featTst)
        
        classDf['classification'] = y_pred
        
        # Create Dataframe only with ref_id's, without duplicates
        ref_id_df = trainDf[[
            trainRefCol, 'ref_id'
        ]].drop_duplicates().sort_values('ref_id')
        ref_id_df.columns = ['class_name', 'ref_fid']
        
        classDf = classDf.merge(
            ref_id_df, how='inner',
            left_on='classification', right_on='ref_fid'
        )
        
        classDf.loc[:, 'classification'] = classDf.class_name
        
        classDf.drop(['ref_fid', 'class_name'], axis=1, inplace=True)
    
    elif method == 'RandomForest':
        from sklearn.ensemble import RandomForestClassifier
        # Get features
        
        features, tvect = txt_to_num_representation(
            trainDf, trainClsCol, __lang=lang, returnTfiDf=True)
        
        featTst = tvect.transform(classDf[clsDataCol])
        
        classifier = RandomForestClassifier(
            n_estimators=1000, random_state=0
        )
        classifier.fit(features, trainDf[trainRefCol])
        
        y_pred = classifier.predict(featTst)
        
        classDf['classification'] = y_pred
    
    elif method == 'LogisticRegression':
        from sklearn.feature_extraction.text import CountVectorizer
        from sklearn.feature_extraction.text import TfidfTransformer
        from sklearn.pipeline                import Pipeline
        from sklearn.linear_model            import LogisticRegression
        
        logreg = Pipeline([
            ('vect', CountVectorizer()),
            ('tfidf', TfidfTransformer()),
            ('clf', LogisticRegression(n_jobs=1, C=1e5, multi_class='auto', solver='lbfgs')),
        ])
        
        logreg.fit(trainDf[trainClsCol], trainDf[trainRefCol])
        
        y_pred = logreg.predict(classDf[clsDataCol])
        
        classDf['classification'] = y_pred
    
    return obj_to_tbl(classDf, outfile)


def txtclsmdl_to_file(train: str, tRef: str, tData: str, outMdl: str, outTf: str | None, method: str = 'NaiveBayes') -> tuple[str, str | None]:
    """
    Fit a text classifier and save the model and vectorizer with ``joblib``.

    Parameters
    ----------
    train : str
        Training table.
    tRef : str
        Class column.
    tData : str
        Text column.
    outMdl : str
        Output model file.
    outTf : str or None
        Output vectorizer file (not used by LogisticRegression, whose pipeline
        includes it).
    method : str, default 'NaiveBayes'
        ``'NaiveBayes'``, ``'LinearSupportVectorMachine'``, ``'RandomForest'``
        or ``'LogisticRegression'``.

    Returns
    -------
    tuple
        (``outMdl``, ``outTf``).
    """
    
    import pandas as pd
    import joblib
    from glass.rd import tbl_to_obj
    
    # Data to Dataframe
    trainDf = tbl_to_obj(train) if type(train) != pd.DataFrame else  train
    
    # Just in case, delete rows with NULL refCol and NULL dataCol
    trainDf = trainDf[pd.notnull(trainDf[tData])]
    trainDf = trainDf[pd.notnull(trainDf[tRef])]
    
    if method == 'NaiveBayes':
        from sklearn.naive_bayes             import MultinomialNB
        from sklearn.feature_extraction.text import CountVectorizer
        from sklearn.feature_extraction.text import TfidfTransformer
        
        """" Train Model """
        # X train is trainClsCol
        # Y train is trainRefCol
        x_train, y_train = trainDf[tData], trainDf[tRef]
    
        tvect = CountVectorizer()
    
        X_train_counts = tvect.fit_transform(x_train)
    
        tfidf_transformer = TfidfTransformer()
    
        X_train_tfidf = tfidf_transformer.fit_transform(X_train_counts)
    
        clf = MultinomialNB().fit(X_train_tfidf, y_train)
    
    elif method == 'LinearSupportVectorMachine':
        from sklearn.svm import LinearSVC
        
        feat, tvect = txt_to_num_representation(
            trainDf, tData, __lang='english', returnTfiDf=True)
        
        # Train model
        clf = LinearSVC().fit(feat, trainDf[tRef])
    
    elif method == 'RandomForest':
        from sklearn.ensemble import RandomForestClassifier
        
        feat, tvect = txt_to_num_representation(
            trainDf, tData, __lang='english', returnTfiDf=True)
        
        clf = RandomForestClassifier(n_estimators=1000, random_state=0)
        clf.fit(feat, trainDf[tRef])
    
    elif method == 'LogisticRegression':
        from sklearn.feature_extraction.text import CountVectorizer
        from sklearn.feature_extraction.text import TfidfTransformer
        from sklearn.pipeline                import Pipeline
        from sklearn.linear_model            import LogisticRegression
        
        clf = Pipeline([
            ('vect', CountVectorizer()), ('tfidf', TfidfTransformer()),
            ('clf', LogisticRegression(
                n_jobs=1, C=1e5, multi_class='auto', solver='lbfgs'))
        ])
        
        clf.fit(trainDf[tData], trainDf[tRef])
    
    if method != 'LogisticRegression':
        joblib.dump(tvect, outTf)
        joblib.dump(clf, outMdl)
    
    else:
        joblib.dump(clf, outMdl)
        outTf=None
    
    return outMdl, outTf


def predict_fm_mdl(mdlFile: str, vFile: str | None, data: str | pd.DataFrame, txtCol: str, method: str = 'NaiveBayes') -> pd.DataFrame:
    """
    Classify texts with a model saved by :func:`txtclsmdl_to_file`.

    Parameters
    ----------
    mdlFile : str
        Model file.
    vFile : str or None
        Vectorizer file.
    data : str or pandas.DataFrame
        Table or DataFrame with the texts.
    txtCol : str
        Text column.
    method : str, default 'NaiveBayes'
        Method used to train the model.

    Returns
    -------
    pandas.DataFrame
        Data with a ``classification`` column.
    """
    
    from joblib  import load
    import pandas as pd
    from glass.rd import tbl_to_obj
    
    classDf = tbl_to_obj(data) if type(data) != pd.DataFrame else data
    classDf = classDf[pd.notnull(classDf[txtCol])]
    
    clf   = load(mdlFile)
    tvect = None if not vFile else load(vFile)
    
    if method == 'NaiveBayes':
        result = clf.predict(tvect.transform(data[txtCol]))
        
        data.loc[:, 'classification'] = result
    
    elif method == 'LinearSupportVectorMachine':
        feaTst = tvect.transform(classDf[txtCol])
        
        y_pred = clf.predict(feaTst)
        
        data.loc[:, 'classification'] = y_pred
    
    elif method == 'RandomForest':
        feaTst = tvect.transform(classDf[txtCol])
        
        y_pred=clf.predict(feaTst)
        
        data.loc[:, 'classification'] = y_pred
    
    elif method == 'LogisticRegression':
        y_pred = clf.predict(classDf[txtCol])
        
        data.loc[:, 'classification'] = y_pred
    
    return data


"""
Query based methods
"""

def get_rows_related_with_event(db: str, tblSchema: dict, words: str | list[str], resultTbl: str,
                                startTime: str | None = None, endTime: str | None = None) -> str:
    """
    Select the rows of a PostgreSQL table whose text contains any of some words
    (optionally within a time window).

    Parameters
    ----------
    db : str
        PostgreSQL database.
    tblSchema : dict
        ``'TNAME'``, ``'TEXTCOL'``, ``'TIMECOL'``, ``'SELCOL'`` and optional
        ``'TEXTCASE'`` (SQL expression for the text).
    words : str or list of str
        Words.
    resultTbl : str
        Output table file.
    startTime : str, optional
        Start of the time window.
    endTime : str, optional
        End of the time window.

    Returns
    -------
    str
        ``resultTbl``.

    Raises
    ------
    ValueError
        If ``tblSchema`` lacks required keys.
    """
    
    from glass.pys import obj_to_lst
    from glass.it  import db_to_tbl
    
    if "TNAME" not in tblSchema or "TEXTCOL" not in tblSchema:
        raise ValueError((
            "tblSchema input should be a dict with at least TNAME and TEXTCOL "
            "keys. The value of the first should be a table name; "
            "the value of the second shoulbe the name of a column with text "
            "to classify!"
        ))
    
    # Words to list
    words = obj_to_lst(words)
    
    cols = None if "SELCOL" not in tblSchema else obj_to_lst(tblSchema["SELCOL"])
    
    like_words = " OR ".join(["{} LIKE '%%{}%%'".format(
        tblSchema["TEXTCOL"], word) for word in words])
    
    time_where = "" if "TIMECOL" not in tblSchema or not startTime \
        or not endTime else (
            " {w} TO_TIMESTAMP({c}, 'YYYY-MM-DD HH24:MI:SS') > "
            "TO_TIMESTAMP('{l}', 'YYYY-MM-DD HH24:MI:SS') AND "
            "TO_TIMESTAMP({c}, 'YYYY-MM-DD HH24:MI:SS') < "
            "TO_TIMESTAMP('{h}', 'YYYY-MM-DD HH24:MI:SS')"
        ).format(
            w="WHERE" if "TEXTCASE" in tblSchema else "AND",
            c=tblSchema["TIMECOL"], l=startTime, h=endTime
        )
    
    Q = (
        "SELECT * FROM ("
            "SELECT {selCols} FROM {tbl}{timeWhr}"
        ") AS foo WHERE {wordsWhr}"
        ).format(
            tbl=tblSchema["TNAME"], wordsWhr=like_words,
            selCols="{} AS {}".format(
                tblSchema["TEXTCASE"], tblSchema["TEXTCOL"]
            ) if not cols else "{}, {} AS {}".format(
                ", ".join(cols), tblSchema["TEXTCASE"], tblSchema["TEXTCOL"]
            ),
            timeWhr=time_where
        ) if "TEXTCASE" in tblSchema else (
            "SELECT {selCols} FROM {tbl} WHERE ({wordsWhr}){timeWhr}"
        ).format(
            selCols=", ".join(cols + [tblSchema["TEXTCOL"]]),
            tbl=tblSchema["TNAME"], wordsWhr=like_words,
            timeWhr=time_where
            
        )
    
    return db_to_tbl(db, Q, resultTbl)
