# psv_and_Sva
Python Scripts for Calculating Pseudo-Velocity and Absolute Velocity Response Spectra Using eqsig.


# 地震動の速度応答スペクトル計算スクリプト

## 概要

本プログラムは，K-NETのCSV形式の加速度時系列から，**擬似速度応答スペクトル（Pseudo-Velocity Response Spectrum; PSV）**と**絶対速度応答スペクトル（Absolute Velocity Response Spectrum; Sva）**を計算するPythonスクリプトです。地震動の解析にはオープンソースの `eqsig` を使用します。

- `psv.py`：PSVを計算する。
- `Sva.py`：絶対速度応答スペクトルを計算する。CSVの読込・前処理・出力に `psv.py` の関数を使用するため，両ファイルを同じフォルダに置く。
- `run.sh`：Linux / WSL（Ubuntu）で仮想環境を作成・再利用し，必要なライブラリを導入したうえで，上記2本を順に実行する。

## 入力データ

コメント・ヘッダーが `#` から始まるK-NET形式のCSVを想定しています。データ部分は次の5列です。

| 列 | 内容 | 単位 |
| --- | --- | --- |
| 1 | 時刻 | 日時文字列（計算には使用しない） |
| 2 | 相対時刻 | s |
| 3 | 南北方向（N-S）の地動加速度 | gal |
| 4 | 東西方向（E-W）の地動加速度 | gal |
| 5 | 上下方向（U-D）の地動加速度 | gal |

相対時刻からサンプリング間隔 `dt` を自動推定します。加速度は `1 gal = 0.01 m/s²` によりSI単位へ変換します。等間隔時系列であることをチェックします。

> **注意**：他のCSV形式，時刻列の配置が異なるCSV，ヘッダーが `#` で始まらないCSVは，そのままでは読み込めない場合があります。

## 実行環境・準備

LinuxまたはWSL（Ubuntu）で，Python 3と `venv` が利用できる必要があります。Pythonパッケージは `numpy`，`scipy`，`matplotlib`，`eqsig` です。

フォルダ例：

```text
project/
├── psv.py
├── Sva.py
├── run.sh
├── input/
│   └── KNG00220110311144721/
│       └── KNG00220110311144721/
│           └── knet/csv/KNG0021103111446.csv
├── venv/      # 初回実行時に作成
└── output/    # 自動作成
```

`run.sh` は，`venv` がなければ `python3 -m venv` で作成し，必要なパッケージが存在しなければ `pip` でインストールします。すでに環境があれば再利用します。

## 実行方法

スクリプトがあるフォルダから：

```bash
bash run.sh
```

デフォルトでは，次の相対パスのCSVを入力します。

```text
./input/KNG00220110311144721/KNG00220110311144721/knet/csv/KNG0021103111446.csv
```

別のCSVを使う場合は，第一引数にそのパスを指定します。

```bash
bash run.sh "./input/other_record.csv"
```

例えば，周期6～10秒，0.2秒刻み，EW成分に限定する場合：

```bash
bash run.sh "./input/other_record.csv" \
  --component EW --period-min 6 --period-max 10 --period-step 0.2
```

個別に実行することもできます（事前にパッケージをインストールしておくこと）。

```bash
python psv.py "./input/other_record.csv" --output-dir ./output
python Sva.py "./input/other_record.csv" --output-dir ./output
```

## 出力ファイル

`run.sh` を実行すると，以下のような4ファイルが `./output` に保存されます。

```text
output/
├── KNG0021103111446_PSV.csv
├── KNG0021103111446_PSV.png
├── KNG0021103111446_Sva.csv
└── KNG0021103111446_Sva.png
```

CSVの第一列は振動系の固有周期 `Period_s`（秒），他の列は成分別の応答スペクトル（cm/s）です。既定ではNS，EW，UDの3成分に加え，水平2成分の**スペクトル値の幾何平均**（`PSV_Horizontal_GM_cm_s` または `Sva_Horizontal_GM_cm_s`）も出力します。幾何平均は回転非依存のRotD50などとは異なります。

PNGは固有周期を横軸，応答スペクトルを縦軸とするグラフです。周期6～10秒の領域が薄く表示されます。計算周期に6～10秒が含まれる場合は，その範囲の平均スペクトル値をターミナルにも表示します。

## 計算内容

### `psv.py`：擬似速度応答スペクトル

各固有周期 $T$，減衰比 $\zeta$ の1自由度振動系に地動加速度 $a_g(t)$ を入力し，相対変位 $u(t)$ を求めます。運動方程式は，

$$
\ddot u+2\zeta\omega_n\dot u+\omega_n^2u=-a_g(t),
\qquad \omega_n=\frac{2\pi}{T}
$$

です。最大相対変位 $S_d=\max_t |u(t)|$ から，

$$
PSV(T)=\omega_n S_d(T)=\frac{2\pi}{T}S_d(T)
$$

を計算します。プログラムでは `eqsig.sdof.pseudo_response_spectra` を呼び出します。**PSVは実際の地動速度でも，最大相対速度でもありません。**

### `Sva.py`：絶対速度応答スペクトル

同じ振動系の相対速度 $\dot u(t)$ を `eqsig.sdof.response_series` から計算します。また，前処理後の地動加速度を台形公式で時間積分し，地動速度 $v_g(t)$ を求めます。

$$
v_{\mathrm{abs}}(t)=\dot u(t)+v_g(t)
$$

として各時刻の絶対速度を計算し，

$$
Sva(T)=\max_t|v_{\mathrm{abs}}(t)|
$$

を出力します。**絶対速度応答はPSVとは異なる量**です。なお，デフォルトで地動速度の初期値は0 cm/sと仮定します。

## 共通オプション

| 引数 | 初期値 | 内容 |
| --- | --- | --- |
| `--damping` | `0.05` | 減衰比（5%） |
| `--period-min` | `0.2` | 計算する最短周期（s） |
| `--period-max` | `15.0` | 計算する最長周期（s） |
| `--period-step` | `0.2` | 周期刻み（s） |
| `--baseline-seconds` | `5.0` | 冒頭5秒の加速度平均値を差し引く（`0`で無効） |
| `--highpass-hz` | `0.03` | 4次Butterworthゼロ位相ハイパスフィルタ（Hz，`0`で無効） |
| `--component` | `ALL` | `NS`，`EW`，`UD`，`ALL`のいずれか |
| `--output-dir` | 入力CSVのフォルダ | 出力先。`run.sh` は `./output` を指定する |
| `--no-plot` | 指定なし | PNGを作らず，CSVだけ保存する |

`Sva.py` には，さらに `--initial-ground-velocity-cm-s`（既定 `0`）があります。

**計算上の制限**：本スクリプトは `period-min >= 20 × dt` を要求します。例えば100 Hz（`dt=0.01 s`）の記録では，最短周期は0.2秒以上です。

## 前処理と注意点

1. **加速度オフセット補正**：冒頭5秒の平均加速度を差し引きます。ただし記録冒頭にすでに地震波が到達している場合，その平均値は静穏時のオフセットとは限りません。必要に応じて `--baseline-seconds` を変更し，結果の安定性を確認してください。
2. **ハイパスフィルタ**：0.03 Hzを既定としていますが，長周期の振幅やSvaの地動速度積分に影響しえます。研究では遮断周波数の感度解析が必要です。
3. **絶対速度の初期条件**：Svaは加速度を積分するため，初期地動速度を0と置く仮定に敏感です。記録が地震動の途中から始まる場合は特に注意してください。
4. **波形長**：長周期応答を計算するには，十分な記録長と後続波の収録が必要です。入力地震波と観測点によって妥当性を確認してください。
5. **PSVとSvaの比較**：同一の入力・減衰比・周期グリッドで比較してください。数値が一致しないこと自体は計算ミスを意味しません。
6. **研究用の確認**：ライブラリのバージョンを記録し，既知の応答スペクトルや別手法で検算することを推奨します。

## 引用・参照

- Nigam, N. C. and Jennings, P. C. (1969): *Calculation of Response Spectra from Strong-Motion Earthquake Records*, Bulletin of the Seismological Society of America, 59, 909–922.
- `eqsig`：https://github.com/eng-tools/eqsig
- Yamamoto et al. (2026): *Characteristic wave-propagation direction of long-period ground motions in the Kanto Plain during the 2024 Noto Peninsula earthquake*, Earth, Planets and Space, 78, 97.

研究発表時には，使用したCSV，前処理条件，減衰比，周期の計算範囲，使用ライブラリのバージョンを記載してください。
