
将 deb 安装包上传至开发板；

终端执行指令

```bash
dpkg -i numpy_2.5.2-1_ls2k0300_loongarch64.deb
dpkg -i opencv-no-lsx_4.13.0-1_ls2k0300_loongarch64.deb
/usr/bin/python3 -c "import cv2, numpy; print(cv2.__version__, numpy.__version__)"
```

输出版本号

4.13.0 2.5.2

支持 cv2 和 imshow() 等。
