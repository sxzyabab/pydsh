'浏览器里的麦克风采集，以及重采样后的 PCM16 WAV'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import math
lazy from .异常 import 录制错误

__all__=['音频工具','录制']


class 音频工具:
    '页面序列取样，以及 WAV 头的小端写入'

    @staticmethod
    def 逐项(序列:object):
        '页面数组和 Python 列表都能逐个取出'
        #没有序列就结束
        if 序列 is None:
            return
        #本地列表直接交
        if isinstance(序列,(list,tuple)):
            for 条目 in 序列:
                yield 条目
            return
        #页面数组按 length 取
        长度=序列.length
        序号=0
        while 序号<长度:
            yield 序列[序号]
            序号=序号+1

    @staticmethod
    def 采样长度(采样:object)->int:
        'Float32Array 用 length，列表用 len'
        if isinstance(采样,(list,tuple)):
            return len(采样)
        return 采样.length

    @staticmethod
    def 读取采样(采样:object,序号:int)->object:
        '按下标读一个浮点样本'
        return 采样[序号]

    @staticmethod
    def 写无符号(字节:bytearray,位置:int,数值:object,宽度:int):
        '按小端写入无符号整数'
        片段=int(数值).to_bytes(宽度,'little',signed=False)
        字节[位置:位置+宽度]=片段

    @staticmethod
    def 写文本(字节:bytearray,位置:int,文本:str):
        '把 ASCII 写进指定偏移'
        序号=0
        for 字符 in 文本:
            字节[位置+序号]=ord(字符)
            序号=序号+1


class 录制:
    '一次麦克风采集。权限框可能在取消之后才落下'
    def __init__(自身,窗口:object,拆除回调:可调用,设备标识:str=''):
        '记下拆除回调和要打开的设备。空标识跟随系统输入'
        自身.拆除回调=拆除回调#从在途表摘掉
        自身.设备标识=设备标识#exact 约束；空则不指定
        自身.窗口=窗口
        自身.流=None#MediaStream
        自身.记录器=None#MediaRecorder
        自身.音频上下文=None#AudioContext
        自身.分析器=None#AnalyserNode
        自身.采样=None#时域缓冲
        自身.块表=[]#录到的 Blob
        自身.已拆=False#拆除只做一次

    def 停全部轨(自身,流:object):
        '停掉这一路媒体的全部轨道'
        if 流 is None:
            return
        for 轨 in 音频工具.逐项(流.getTracks()):
            轨.stop()

    def 预览(自身,出错:可调用|None=None):
        '只打开选定麦克风和分析器，不录音。已取消的授权立刻停轨'
        #浏览器没有媒体设备就不能录
        设备接口=自身.窗口.navigator.mediaDevices
        if 设备接口 is None:
            raise 录制错误('当前浏览器不支持录音，请使用支持麦克风的浏览器。')
        #指定了设备就用 exact，并打开回声和噪声抑制
        音频={'echoCancellation':True,'noiseSuppression':True}
        if 自身.设备标识!='':
            音频['deviceId']={'exact':自身.设备标识}
        try:
            流=设备接口.getUserMedia({'audio':音频,'video':False})
        except Exception as 错误:
            #DOMException 名：拒绝是权限，找不到或约束失败是设备缺失
            错误名=getattr(错误,'name',None)
            if 错误名=='NotAllowedError':
                raise 录制错误('麦克风权限未开启，请在浏览器和系统设置中允许访问。')
            if 错误名=='NotFoundError' or 错误名=='OverconstrainedError':
                raise 录制错误('麦克风不可用，请选择其他输入设备')
            raise
        自身.流=流
        try:
            #接上分析器，只分析不播放；轨道结束就中断
            自身.音频上下文=自身.窗口.AudioContext()
            自身.采样=自身.窗口.Float32Array(256)
            自身.分析器=自身.音频上下文.createAnalyser()
            自身.分析器.fftSize=自身.采样.length
            音源=自身.音频上下文.createMediaStreamSource(流)
            音源.connect(自身.分析器)
            for 轨 in 音频工具.逐项(流.getTracks()):
                def 轨结束(事件:object,这一轨出错:可调用|None=出错):
                    '设备中途断开'
                    自身.中断(这一轨出错)
                轨.addEventListener('ended',轨结束)
        except Exception:
            #分析器没接上就放掉已打开的设备，再把原因抛出去
            自身.拆除()
            raise

    def 开始(自身,出错:可调用|None=None):
        '打开麦克风并开始录音。已取消的授权立刻停轨'
        #浏览器没有 MediaRecorder 就不能录
        记录器类=自身.窗口.MediaRecorder
        if 记录器类 is None:
            raise 录制错误('当前浏览器不支持录音，请使用支持麦克风的浏览器。')
        自身.预览(出错)
        try:
            自身.记录器=记录器类(自身.流)
            def 有数据(事件:object):
                '有内容才留下'
                数据=事件.data
                if 数据 is not None and 数据.size>0:
                    自身.块表.append(数据)
            def 录出错(事件:object):
                '录音器失败'
                自身.中断(出错)
            自身.记录器.addEventListener('dataavailable',有数据)
            自身.记录器.addEventListener('error',录出错)
            自身.记录器.start()
        except Exception:
            自身.拆除()
            raise

    def 中断(自身,出错:可调用|None):
        '设备或录音器中断。关闭失败不能挡住通知'
        if 自身.已拆:
            return
        try:
            自身.拆除()
        except Exception as 关闭错误:
            #关闭失败不能掩盖中断，所以丢掉这次异常
            关闭错误=None
        try:
            if 出错 is not None:
                出错(录制错误('录音中断，请重试。'))
        except Exception as 处理错误:
            #界面回调自己失败时留下日志
            自身.窗口.console['error']('Speech recording error handler failed',处理错误)

    def 振幅(自身)->float:
        '当前 RMS。还没采集时是 0'
        if 自身.分析器 is None or 自身.采样 is None:
            return 0
        自身.分析器.getFloatTimeDomainData(自身.采样)
        合计=0
        长度=音频工具.采样长度(自身.采样)
        序号=0
        while 序号<长度:
            样本值=音频工具.读取采样(自身.采样,序号)
            合计=合计+样本值*样本值
            序号=序号+1
        if 长度==0:
            return 0
        return math.sqrt(合计/长度)

    def 设备信息(自身)->dict|None:
        '实际打开的音轨名称和设备组。没在采集时没有'
        if 自身.流 is None:
            return None
        轨列表=自身.流.getAudioTracks()
        轨=None
        for 一项 in 音频工具.逐项(轨列表):
            轨=一项
            break
        if 轨 is None:
            return None
        设置=轨.getSettings()
        #设置可能是字典，也可能是页面对象
        if isinstance(设置,dict):
            设备组=设置.get('groupId') or ''
        elif 设置 is None:
            设备组=''
        else:
            设备组=设置.groupId
            if 设备组 is None:
                设备组=''
        return {'label':轨.label,'groupId':设备组}

    def 停止(自身,最长秒:object)->bytes:
        '结束采集，重采样到 16 kHz，返回 WAV。无论成败都拆除'
        #没在录就拆掉，并当作空录音
        记录器=自身.记录器
        音频上下文=自身.音频上下文
        if 记录器 is None or 音频上下文 is None or 记录器.state!='recording':
            自身.拆除()
            raise 录制错误('未识别到语音')
        try:
            #等停止结果，再放麦克风、解码，并截到宿主允许的时长
            完成={'停':False,'错':None}
            def 已停(事件:object):
                '录音器已经停止'
                完成['停']=True
            def 停出错(事件:object):
                '停止时失败'
                完成['错']=录制错误('未识别到语音')
            记录器.addEventListener('stop',已停)
            记录器.addEventListener('error',停出错)
            记录器.stop()
            if 完成['错'] is not None:
                raise 完成['错']
            自身.停全部轨(自身.流)
            类型=记录器.mimeType
            音频块=自身.窗口.Blob(自身.块表,{'type':类型})
            if 音频块.size==0:
                raise 录制错误('未识别到语音')
            缓冲=音频块.arrayBuffer()
            解码=音频上下文.decodeAudioData(缓冲)
            时长=解码.duration
            if 时长>最长秒:
                时长=最长秒
            帧数=int(时长*16000)
            if 帧数<1:
                帧数=1
            #离线重采样到 16 kHz 单声道，取第一声道编成 WAV
            离线=自身.窗口.OfflineAudioContext(1,帧数,16000)
            缓冲源=离线.createBufferSource()
            缓冲源.buffer=解码
            缓冲源.connect(离线.destination)
            缓冲源.start()
            重采样=离线.startRendering()
            采样=重采样.getChannelData(0)
            #头 44 字节，每个样本再占两字节
            长度=音频工具.采样长度(采样)
            字节=bytearray(44+长度*2)
            #按 WAV 小端布局写头
            音频工具.写文本(字节,0,'RIFF')#组标识
            音频工具.写无符号(字节,4,len(字节)-8,4)#文件长度减 8
            音频工具.写文本(字节,8,'WAVE')#格式
            音频工具.写文本(字节,12,'fmt ')#fmt 块
            音频工具.写无符号(字节,16,16,4)#fmt 块长度
            音频工具.写无符号(字节,20,1,2)#PCM
            音频工具.写无符号(字节,22,1,2)#单声道
            音频工具.写无符号(字节,24,16000,4)#采样率
            音频工具.写无符号(字节,28,32000,4)#字节率
            音频工具.写无符号(字节,32,2,2)#块对齐
            音频工具.写无符号(字节,34,16,2)#位深
            音频工具.写文本(字节,36,'data')#数据块
            音频工具.写无符号(字节,40,长度*2,4)#数据长度
            #样本钳到 [-1, 1] 后取整，半数远离零，写成小端 PCM16
            序号=0
            while 序号<长度:
                样本值=音频工具.读取采样(采样,序号)
                if 样本值>1:
                    样本值=1
                if 样本值<-1:
                    样本值=-1
                幅度=32768 if 样本值<0 else 32767#负向多一位
                带半=样本值*幅度
                if 带半>=0:
                    整数=int(带半+0.5)
                else:
                    整数=int(带半-0.5)
                字节[44+序号*2:44+序号*2+2]=int(整数).to_bytes(2,'little',signed=True)
                序号=序号+1
            return bytes(字节)
        finally:
            自身.拆除()

    def 拆除(自身):
        '释放这一次采集，并作废还没落下的授权'
        if 自身.已拆:
            return
        自身.已拆=True
        try:
            if 自身.记录器 is not None and 自身.记录器.state=='recording':
                自身.记录器.stop()
            自身.停全部轨(自身.流)
            自身.流=None
            上下文=自身.音频上下文
            自身.音频上下文=None
            自身.分析器=None
            自身.块表=[]
            if 上下文 is not None and 上下文.state!='closed':
                上下文.close()
        finally:
            #关闭失败也要通知拥有者，把它从在途表摘掉
            自身.拆除回调()
