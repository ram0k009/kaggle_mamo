import os
import time

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor


def sku_stats(d):
    d = d.reset_index(drop=True)
    return pd.Series({
        'peak_month': d.loc[d['sales_rel'].idxmax(), 'month_num'],
        'trough_month': d.loc[d['sales_rel'].idxmin(), 'month_num'],
        'cv': d['sales_rel'].std() / max(d['sales_rel'].mean(), 1e-6),
        'slope': np.polyfit(np.arange(len(d)), d['sales_rel'].values, 1)[0],
    })


sku_features = ['peak_month', 'trough_month', 'cv', 'slope']


def main():
    start = time.time()
    os.makedirs('submissions', exist_ok=True)

    train = pd.read_csv('data/train.csv')
    test = pd.read_csv('data/test.csv')

    month_cols = [c for c in train.columns if c.startswith('20')]
    train_long = train.melt(id_vars=['sku', 'unit'], value_vars=month_cols,
                            var_name='month', value_name='sales')

    future = test[['sku', 'unit', 'month']].copy()
    future['sales'] = np.nan
    df = pd.concat([train_long[['sku', 'unit', 'month', 'sales']], future], ignore_index=True)
    df = df.sort_values(['sku', 'month']).reset_index(drop=True)

    g = df.groupby('sku')['sales']
    df['lag_12'] = g.shift(12)
    df['month_num'] = df['month'].str[-2:].astype(int)
    df['quarter'] = (df['month_num'] - 1) // 3 + 1
    for h in [1, 2, 3]:
        df['lag_h' + str(h)] = g.shift(h)
        df['mean_3_h' + str(h)] = g.transform(lambda x: x.shift(h).rolling(3, min_periods=1).mean())
        df['mean_12_h' + str(h)] = g.transform(lambda x: x.shift(h).rolling(12, min_periods=1).mean())
        df['std_6_h' + str(h)] = g.transform(lambda x: x.shift(h).rolling(6, min_periods=1).std()).fillna(0)

    last_month = '2021-11'
    train_part = df[df['month'] <= last_month].copy()
    test_part = df[df['month'] > last_month].copy()
    future_months = sorted(test_part['month'].unique())

    scale = train_part.dropna(subset=['lag_12']).groupby('sku')['sales'].mean().replace(0, 1)
    train_part['sales_rel'] = train_part['sales'] / train_part['sku'].map(scale)
    season_idx = train_part.groupby('month_num')['sales_rel'].median()
    stats = train_part.dropna(subset=['sales_rel']).groupby('sku')[['sales_rel', 'month_num']].apply(sku_stats)

    for x in (train_part, test_part):
        x['scale'] = x['sku'].map(scale)
        x['season_idx'] = x['month_num'].map(season_idx)
        x['lag_12_rel'] = x['lag_12'] / x['scale']
        for h in [1, 2, 3]:
            x['lag_rel_h' + str(h)] = x['lag_h' + str(h)] / x['scale']
            x['mean_3_rel_h' + str(h)] = x['mean_3_h' + str(h)] / x['scale']
            x['mean_12_rel_h' + str(h)] = x['mean_12_h' + str(h)] / x['scale']
            x['std_6_rel_h' + str(h)] = x['std_6_h' + str(h)] / x['scale']
        for c in sku_features:
            x[c] = x['sku'].map(stats[c])

    test_full = test_part.fillna(0).copy()
    pred_gb = np.zeros(len(test_full))

    for h in [1, 2, 3]:
        features_h = ['lag_rel_h' + str(h), 'lag_12_rel', 'season_idx', 'quarter',
                      'mean_3_rel_h' + str(h), 'mean_12_rel_h' + str(h),
                      'std_6_rel_h' + str(h)] + sku_features
        train_h = train_part.dropna(subset=['lag_12', 'mean_3_h' + str(h)]).fillna(0)
        model_h = GradientBoostingRegressor(loss='absolute_error', random_state=42)
        model_h.fit(train_h[features_h], train_h['sales'] / train_h['scale'])

        mask = (test_full['month'] == future_months[h - 1]).values
        pred_gb[mask] = model_h.predict(test_full.loc[mask, features_h]) * test_full.loc[mask, 'scale'].values

    final_preds = 0.8 * pred_gb + 0.2 * test_full['lag_12'].values

    test_full['id'] = test_full['sku'].astype(str) + '_' + test_full['month']
    test_full['prediction'] = final_preds

    submission = test[['id']].merge(test_full[['id', 'prediction']], on='id', how='left')
    submission.to_csv('submissions/submission.csv', index=False)
    print('Готово: submissions/submission.csv, строк:', len(submission),
          ', время:', round(time.time() - start, 1), 'сек')


if __name__ == "__main__":
    main()