'播放所需的波形打包：给一段 PCM 补 WAV 头，再编成浏览器可直接播的 data 地址'
from __future__ import annotations
lazy import base64

__all__=['波形工具','采样字节']

采样字节=2#16 位单声道 PCM 每样本两字节


class 波形工具:
    'PCM 补 WAV 头并编成浏览器可播的 data 地址'

    @staticmethod
    def 块标识(文本:str)->bytes:
        'WAV 头里的四字符块标识'
        return 文本.encode('ascii')

    @staticmethod
    def 波形地址(帧表:list,采样率:int)->str:
        '把一段的帧拼起来，交出 data 地址。地址随描述进页面，页面不需要对象地址与回收'
        字节=bytes()
        for 帧 in 帧表:
            字节=字节+帧
        数据长=len(字节)
        头=(波形工具.块标识('RIFF')+(36+数据长).to_bytes(4,'little')+波形工具.块标识('WAVE')
            +波形工具.块标识('fmt ')+(16).to_bytes(4,'little')
            +(1).to_bytes(2,'little')#PCM
            +(1).to_bytes(2,'little')#单声道
            +采样率.to_bytes(4,'little')+(采样率*采样字节).to_bytes(4,'little')
            +采样字节.to_bytes(2,'little')+(16).to_bytes(2,'little')#块对齐与位深
            +波形工具.块标识('data')+数据长.to_bytes(4,'little'))
        编码=base64.b64encode(头+字节).decode('ascii')
        return 'data:audio/wav;base64,'+编码
