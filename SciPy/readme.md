
# 科学计算

## SciPy and Matplotlib

安装 SciPy 软件包

```bash
apt instal scipy
```

### matplotlib

安装 matplotlib 需要 4GB 空间，这里使用预编译软件包

```bash
apt install cycler six \
        dateutil fonttools \
        kiwisolver openjpeg \
        packaging pillow \
        pyparsing openblas
dpkg -i numpy_2.5.2_ls2k0300_loongarch64.deb
dpkg -i contourpy_1.4.0_ls2k0300_loongarch64.deb
dpkg -i matplotlib_3.11.1_ls2k0300_loongarch64.deb
```

numpy 软件包见：[opencv/numpy.deb](https://github.com/h2457528767/Loongson_LS2K0300/tree/main/OpenCV) . 


## 使用方法

注意使用 matplotlib 显示图像 plt.show() 需要

```python
import matplotlib
matplotlib.use("TkAgg", force=True)
import matplotlib.pyplot as plt
```

matplotlib 画曲线只是生成一个 RGB 缓冲区，真正把它变成窗口要交给 Tk/Qt/GTK 之一。`TkAgg` = 用 Tk 开窗 + Agg 负责光栅化，这就是 `force=True` 之后能弹窗的原因。
