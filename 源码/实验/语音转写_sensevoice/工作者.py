from __future__ import annotations
lazy import json,os,sys,time
lazy from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
lazy from urllib.parse import parse_qs,urlparse
lazy from hmac import compare_digest
lazy from ..语音转写 import 波形工具
lazy from .异常 import 语音输入错误
lazy from .配置 import sensevoice配置
lazy from .输入 import 语言表

if __name__=='__main__':
    #私有子进程入口；Host 拥有终止，stdout 只报就绪
    原始=json.loads(sys.argv[1])
    路径={'model':原始['model'],'tokens':原始['tokens'],'vad':原始['vad']}
    配置={**sensevoice配置.model_validate({} if 原始 is None else 原始).转字典(),**路径}
    令牌=os.environ['DSH_SPEECH_TOKEN']
    if len(令牌)!=64:
        raise RuntimeError('invalid speech token')
    del os.environ['DSH_SPEECH_TOKEN']
    最大音频字节=配置['maxAudioBytes']
    #加载一对本地模型；每条录音重置 VAD 并更新语言提示
    import sherpa_onnx#原生 ONNX 绑定很重，只有真正做推理的子进程才装载
    识别器=sherpa_onnx.OfflineRecognizer.from_sense_voice(
        model=配置['model'],
        tokens=配置['tokens'],
        num_threads=配置['threads'],
        language='auto',
        use_itn=True,
        provider='cpu',
    )
    活动检测配置=sherpa_onnx.VadModelConfig()
    活动检测配置.silero_vad.model=配置['vad']
    活动检测配置.silero_vad.threshold=配置['vadThreshold']
    活动检测配置.silero_vad.min_silence_duration=配置['minSilenceSeconds']
    活动检测配置.silero_vad.min_speech_duration=配置['minSpeechSeconds']
    活动检测配置.silero_vad.max_speech_duration=配置['segmentSeconds']
    活动检测配置.sample_rate=16000
    活动检测配置.num_threads=配置['threads']
    活动检测配置.provider='cpu'
    检测器=sherpa_onnx.VoiceActivityDetector(活动检测配置,配置['segmentSeconds']+配置['minSilenceSeconds']+1)
    def 转写(音频:object,语言:str)->dict:
        '同步推理，不出进程'
        #校验录音后再碰原生识别器
        if 语言 not in 语言表:
            raise 语音输入错误('不支持的 SenseVoice 语言')
        if len(音频)>配置['maxAudioBytes']:
            raise 语音输入错误('语音音频超过了工作进程的字节上限')
        try:
            音频秒=波形工具.校验波形(音频,配置['maxAudioBytes']/32000)
        except Exception as 错误:
            包装=语音输入错误('语音 WAV 无效')
            包装.__cause__=错误
            raise 包装
        波形体=memoryview(音频)[44:]
        样本=[]
        下标=0
        while 下标+2<=len(波形体):
            样本值=int.from_bytes(波形体[下标:下标+2],'little',signed=True)
            样本.append(样本值/32768)
            下标+=2
        开始=time.perf_counter()
        文本=[]
        def 排空():
            '取出全部 VAD 段'
            while not 检测器.empty():
                语音段=检测器.front
                识别流=识别器.create_stream()
                识别流.accept_waveform(16000,语音段.samples)
                识别器.decode_stream(识别流)
                文本.append(识别器.get_result(识别流).text.strip())
                检测器.pop()
        偏移=0
        while 偏移<len(样本):
            检测器.accept_waveform(样本[偏移:偏移+512])
            排空()
            偏移+=512
        检测器.flush()
        排空()
        检测器.reset()
        return {
            'text':' '.join(片段文本 for 片段文本 in 文本 if 片段文本).strip(),
            'audioSeconds':音频秒,
            'inferenceSeconds':(time.perf_counter()-开始),
        }
    #绑定临时环回监听；模型加载完成后再公布就绪
    期望=('Bearer '+令牌).encode('utf-8')
    class 处理(BaseHTTPRequestHandler):
        '私有认证转写入口'
        def log_message(自身,*位置参数:object):
            '不向 stderr 打访问日志'
            return
        def 回复(自身,状态:int,应答值:dict):
            'JSON 应答'
            应答体=json.dumps(应答值).encode('utf-8')
            自身.send_response(状态)
            自身.send_header('content-type','application/json')
            自身.send_header('content-length',str(len(应答体)))
            自身.end_headers()
            自身.wfile.write(应答体)
        def do_POST(自身):
            '只接受 /transcribe'
            授权=(自身.headers.get('authorization') or '').encode('utf-8')
            if len(授权)!=len(期望) or not compare_digest(授权,期望):
                自身.回复(401,{'error':'Unauthorized'})
                return
            解析=urlparse(自身.path)
            if 解析.path!='/transcribe':
                自身.回复(404,{'error':'Unknown endpoint'})
                return
            长度文本=自身.headers.get('content-length')
            try:
                长度=int(长度文本)
            except (TypeError,ValueError):
                自身.回复(413,{'error':'语音音频大小无效','code':'invalid-input'})
                return
            if 长度<46 or 长度>最大音频字节:
                自身.回复(413,{'error':'语音音频大小无效','code':'invalid-input'})
                return
            音频=自身.rfile.read(长度)
            语言=(parse_qs(解析.query).get('language') or ['auto'])[0]
            try:
                自身.回复(200,转写(音频,语言))
            except 语音输入错误 as 错误:
                自身.回复(400,{'error':str(错误),'code':'invalid-input'})
            except Exception as 错误:
                自身.回复(500,{'error':str(错误)})
        def do_GET(自身):
            '未知'
            自身.回复(404,{'error':'Unknown endpoint'})
    服务器=ThreadingHTTPServer(('127.0.0.1',0),处理)
    服务={'server':服务器,'port':服务器.server_address[1]}
    sys.stdout.write(json.dumps({'port':服务['port']})+'\n')
    sys.stdout.flush()
    服务['server'].serve_forever()
