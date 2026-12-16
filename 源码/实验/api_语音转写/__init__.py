import base64,math
from ...基础设施.通用工具 import 严格解码base64
from ...依赖.cordis import 服务
from ...依赖.schemastery import 自然数字段,数字字段,字典字段
from ..语音转写 import 校验波形
from .异常 import 语音转写错误
from . import (
    类型,
)

__all__=['配置','语音转写插件']

配置=字典字段(字典结构={
    'maxAudioBytes':自然数字段(最小=46,默认值=4*1024*1024),
    'maxDurationSeconds':数字字段(最小=1,默认值=120),
})

def 获取配置(配置值,字段名,缺省):
    '配置映射缺席用缺省'
    if 配置值 is None or 字段名 not in 配置值:
        return 缺省
    return 配置值[字段名]

class 语音转写插件(服务):
    '带认证、可取消的语音能力 Client 入口'
    依赖=['speechToText']
    Config=配置

    def __init__(自身,上下文,配置值=None):
        '登记 speechController'
        super().__init__(上下文,'speechController')
        自身.上下文=上下文
        自身.最大音频字节=获取配置(配置值,'maxAudioBytes',4*1024*1024)
        自身.最大时长秒=获取配置(配置值,'maxDurationSeconds',120)

    def 限制(自身):
        '录音接收上限'
        return {'maxAudioBytes':自身.最大音频字节,'maxDurationSeconds':自身.最大时长秒}

    def catalog(自身):
        '读提供方选择，不准备识别器'
        return {**自身.上下文.speechToText.获取快照(),**自身.限制()}

    def follow(自身,signal=None):
        '独立于 Session 的就绪流'
        for 快照 in 自身.上下文.speechToText.跟随():
            yield {**快照,**自身.限制()}

    def configure(自身,patch):
        '持久化识别偏好'
        return 自身.上下文.speechToText.配置选择(patch)

    def prepare(自身,providerId,options=None):
        '启动或加入 Host 准备任务'
        自身.上下文.speechToText.准备(providerId,options)

    def cancelPreparation(自身,providerId):
        '显式取消准备'
        return 自身.上下文.speechToText.取消准备(providerId)

    def transcribe(自身,request,signal=None):
        '校验规范 base64 WAV 后走指定提供方'
        编码=request['audioBase64']
        上限=math.ceil(自身.最大音频字节/3)*4
        if len(编码)>上限:
            raise 语音转写错误('音频无效或超过配置的字节上限 (speech/invalid-audio: encoding-or-size)')
        def 转换失败(错误):#校验或转写失败
            '本包错误原样抛出；其余包成转写失败'
            if isinstance(错误,语音转写错误):
                raise 错误
            原因=str(错误)
            raise 语音转写错误(原因+' (speech/transcription-failed)')
        try:
            音频=严格解码base64(编码)
            if len(音频)>自身.最大音频字节:
                raise RuntimeError('音频超过了配置的字节上限')
            校验波形(音频,自身.最大时长秒)
            请求={'audio':音频}
            if 'providerId' in request and request['providerId'] is not None:
                请求['providerId']=request['providerId']
            if 'language' in request and request['language'] is not None:
                请求['language']=request['language']
            规格=自身.上下文.speechToText.解析(请求)
            return 自身.上下文.speechToText.转写(规格)
        except Exception as 错误:
            转换失败(错误)

default=语音转写插件
