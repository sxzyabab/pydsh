from __future__ import annotations
lazy import re

__all__=['颜色工具']

通道模式=re.compile(r'[0-9.]+')


class 颜色工具:
    '算终端颜色的相对亮度'

    @staticmethod
    def 亮度(颜色:str)->float:
        'sRGB 相对亮度。0.04045 以下走线性段，以上走伽马段'
        if 颜色.startswith('#'):
            通道=[int(颜色[1:3],16),int(颜色[3:5],16),int(颜色[5:7],16)]
        else:
            通道=[float(项) for 项 in 通道模式.findall(颜色)]
        线性=[]
        for 项 in 通道[:3]:
            值=项/255
            if 值<=0.04045:
                线性.append(值/12.92)
            else:
                线性.append(((值+0.055)/1.055)**2.4)
        return 0.2126*线性[0]+0.7152*线性[1]+0.0722*线性[2]
