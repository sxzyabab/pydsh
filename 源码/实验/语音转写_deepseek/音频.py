'上传前的录音校验与 DeepSeek 语音识别接口要的分段正文'
from __future__ import annotations
lazy import uuid
lazy from dataclasses import dataclass as 数据类
lazy from ..语音转写 import 波形工具
lazy from .异常 import 深求音频无效

__all__=['分段正文','深求转写音频工具']

@数据类
class 分段正文:
    '一次上传的正文与它的内容类型'
    正文:bytes
    内容类型:str

class 深求转写音频工具:
    'DeepSeek 转写上传前的录音校验与分段编码'
    @staticmethod
    def 录音秒数(音频:object,最长秒:int|float,最大字节:int)->float:
        '上传前按规范 WAV、时长与服务端体积上限校验录音；不合规按音频无效拒绝'
        try:
            秒=波形工具.校验波形(音频,最长秒)
        except RuntimeError as 错误:#校验波形把格式与时长两种拒绝写成同一类，这里按本提供方的分类重述
            raise 深求音频无效(
                '录音必须是规范的 16 kHz 单声道 PCM16 WAV，且不超过 '+str(最长秒)+' 秒',
            ) from 错误
        if len(音频)>最大字节:
            raise 深求音频无效(
                '录音为 '+str(len(音频))+' 字节，服务端只接受 '+str(最大字节)+' 字节',
            )
        return 秒

    @staticmethod
    def 分段编码(录音:object)->分段正文:
        '把录音编成服务端唯一接收的 file 字段；字段名、文件名与内容类型都是接口约定'
        边界='dsh-speech-'+uuid.uuid4().hex
        头部文本=(
            '--'+边界+'\r\n'
            'Content-Disposition: form-data; name="file"; filename="recording.wav"\r\n'
            'Content-Type: audio/wav\r\n\r\n'
        )
        头尾=b''.join([
            头部文本.encode('utf-8'),
            bytes(录音),
            ('\r\n--'+边界+'--\r\n').encode('utf-8'),
        ])
        return 分段正文(正文=头尾,内容类型='multipart/form-data; boundary='+边界)
