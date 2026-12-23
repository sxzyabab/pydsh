'播放所需的波形打包：给一段 PCM 补 WAV 头，再编成浏览器可直接播的 data 地址'
from __future__ import annotations
import base64

__all__=['包成波形','波形地址','采样字节']

采样字节=2#16 位单声道 PCM 每样本两字节


def _块标识(文本:str)->bytes:
    'WAV 头里的四字符块标识'
    return 文本.encode('ascii')


def 包成波形(pcm字节:bytes,采样率:int)->bytes:
    '补 44 字节 WAV 头，让浏览器能直接解出这段 PCM。字段按 WAV 的小端布局逐个写'
    数据长=len(pcm字节)
    头=(_块标识('RIFF')+(36+数据长).to_bytes(4,'little')+_块标识('WAVE')
        +_块标识('fmt ')+(16).to_bytes(4,'little')
        +(1).to_bytes(2,'little')#PCM
        +(1).to_bytes(2,'little')#单声道
        +采样率.to_bytes(4,'little')+(采样率*采样字节).to_bytes(4,'little')
        +采样字节.to_bytes(2,'little')+(16).to_bytes(2,'little')#块对齐与位深
        +_块标识('data')+数据长.to_bytes(4,'little'))
    return 头+pcm字节


def 波形地址(帧表:list,采样率:int)->str:
    '把一段的帧拼起来，交出 data 地址。地址随描述进页面，页面不需要对象地址与回收'
    字节=bytes()
    for 帧 in 帧表:
        字节=字节+帧
    编码=base64.b64encode(包成波形(字节,采样率)).decode('ascii')
    return 'data:audio/wav;base64,'+编码
