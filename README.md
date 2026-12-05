# psv_and_Sva
Python Scripts for Calculating Pseudo-Velocity and Absolute Velocity Response Spectra Using eqsig.


# 地震動の速度応答スペクトル計算スクリプト

## 概要

本プログラムは，K-NETの加速度時系列データを使用して，**擬似速度応答スペクトル（Pseudo-Velocity Response Spectrum; PSV）**および**絶対速度応答スペクトル（Absolute Velocity Response Spectrum; Sva）**を計算するPythonスクリプトです。

応答スペクトルの計算には，オープンソースのPythonライブラリ`eqsig`を使用します。

## スクリプトの構成

| ファイル | 機能 |
|---|---|
| `psv.py` | 擬似速度応答スペクトル（PSV）の計算 |
| `Sva.py` | 絶対速度応答スペクトル（Sva）の計算 |
| `run.sh` | 仮想環境の構築，必要なライブラリの導入，両スクリプトの一括実行 |

`Sva.py`は`psv.py`の共通関数を使用するため，両ファイルを同じディレクトリに配置する必要があります。

## 入力データ

K-NETのCSV形式の加速度時系列を読み込みます。

- 相対時刻（秒）
- NS成分の加速度（gal）
- EW成分の加速度（gal）
- UD成分の加速度（gal）

サンプリング間隔はCSVから自動判定し，加速度をSI単位に変換します。

## 計算方法

### 擬似速度応答スペクトル（PSV）

各固有周期・減衰比に対する1自由度振動系の最大相対変位から，擬似速度応答を計算します。

\[
PSV(T)=\frac{2\pi}{T}\max_t|u(t)|
\]

ここで，\(T\)は固有周期，\(u(t)\)は地盤に対する振動系の相対変位です。

`eqsig.sdof.pseudo_response_spectra()`を使用します。

### 絶対速度応答スペクトル（Sva）

振動系の相対速度と地動速度を時刻ごとに加え，絶対速度の最大値を計算します。

\[
Sva(T)=\max_t|\dot{u}(t)+\dot{x}_g(t)|
\]

相対速度は`eqsig.sdof.response_series()`で求め，地動速度は加速度記録の時間積分から計算します。

## 前処理

両スクリプトでは，デフォルトで次の前処理を行います。

- 記録冒頭5秒間の平均加速度を除去
- 4次Butterworthハイパスフィルタ（0.03 Hz）を適用
- 加速度をgalからm/s²に変換

地震動の途中から記録が始まっている場合，冒頭5秒の平均値を静穏時のオフセットとみなせないことがあります。また，絶対速度応答は地動速度の初期値やベースライン補正に敏感です。研究用途では，前処理条件による結果の変化を確認してください。

## 実行方法

WSL（Ubuntu）では，次のコマンドで実行します。

```bash
bash run.sh
```

別のCSVを指定する場合は，

```bash
bash run.sh "./input/example.csv"
```

とします。

## 出力

計算結果は`./output`ディレクトリに保存されます。

- `入力ファイル名_PSV.csv`
- `入力ファイル名_PSV.png`
- `入力ファイル名_Sva.csv`
- `入力ファイル名_Sva.png`

CSVには，各固有周期のNS・EW・UD成分の応答スペクトル値（cm/s）を出力します。3成分すべてを計算した場合は，水平2成分のスペクトル値の幾何平均も出力します。

デフォルトの計算条件は，減衰比5％，固有周期0.2～15秒，周期刻み0.2秒です。

## 参考文献

Nigam, N. C. and Jennings, P. C. (1969). Calculation of response spectra from strong-motion earthquake records. *Bulletin of the Seismological Society of America*, 59, 909–922.

eqsig: https://github.com/eng-tools/eqsig
