'设备识别：由来源与私有键推出稳定的公开目录标识'
from __future__ import annotations
lazy import hashlib
lazy import json
lazy import re

__all__=['浏览器配置来源','识别工具']

浏览器配置来源='browser-profile'#内建识别来源名，随目录一起登记

配置键格式=re.compile(r'^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$')


class 识别工具:
    '由来源与私有键推出稳定的公开目录标识'
    @staticmethod
    def 是浏览器配置键(证据:object)->bool:
        '证据是不是浏览器按来源保存的小写 UUIDv4'
        return isinstance(证据,str) and 配置键格式.fullmatch(证据) is not None

    @staticmethod
    def 识别设备标识(来源:str,键:str)->str:
        '由来源与键推出不暴露键本身的公开标识'
        if 来源==浏览器配置来源:
            #浏览器配置来源用固定前缀，与别的来源不共域
            原料=b'dsh-device-hub/browser-profile\0'+键.encode('utf-8')
        else:
            #别的来源把来源名一起入摘要，同名键才不会被当成同一台设备
            组合=json.dumps([来源,键],ensure_ascii=False,separators=(',',':'))
            原料=b'dsh-device-hub/recognition\0'+组合.encode('utf-8')
        字节=bytearray(hashlib.sha256(原料).digest()[:16])
        #按 UUIDv8 的版本位与变体位改写，标识才不会与真 UUID 混淆
        字节[6]=(字节[6]&0x0f)|0x80
        字节[8]=(字节[8]&0x3f)|0x80
        十六进制=字节.hex()
        return (十六进制[0:8]+'-'+十六进制[8:12]+'-'+十六进制[12:16]+'-'
            +十六进制[16:20]+'-'+十六进制[20:32])
