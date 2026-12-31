from __future__ import annotations
import hashlib,json,os,platform,sys

__all__=['运行时准备工具']

支持平台=('darwin-arm64','darwin-x64','linux-arm64','linux-x64','win32-x64')

class 运行时准备工具:
    'SenseVoice 本地运行时路径、资产哈希与缓存校验'
    @staticmethod
    def 匹配资产(路径:str,资产:dict)->bool:
        '大小与 sha256 都对才算命中'
        if not os.path.isfile(路径):
            if not os.path.exists(路径):
                return False
            raise RuntimeError('语音资源不是普通文件：'+路径)
        if os.path.getsize(路径)!=资产['bytes']:
            return False
        摘要=hashlib.sha256()
        with open(路径,'rb') as 文件:
            while True:
                数据块=文件.read(1024*1024)
                if not 数据块:
                    break
                摘要.update(数据块)
        return 摘要.hexdigest()==资产['sha256']

    @staticmethod
    def 解析运行时(配置:dict)->dict:
        '钉死平台与锁文件路径'
        系统=sys.platform
        架构=platform.machine().lower()
        if 架构 in ('amd64','x86_64'):
            架构='x64'
        elif 架构 in ('aarch64','arm64'):
            架构='arm64'
        平台名=系统+'-'+架构
        if 平台名 not in 支持平台:
            raise RuntimeError(平台名+' 上没有本地语音')
        锁路径=os.path.join(os.path.dirname(__file__),'运行时','静态资产.json')
        with open(锁路径,'r',encoding='utf-8') as 文件:
            资产锁=json.load(文件)
        模型根=配置['modelDirectory'] or os.path.join(配置['dataRoot'],'models','sensevoice-onnx')
        路径={
            'model':os.path.join(模型根,资产锁['models'][配置['precision']]['name']),
            'tokens':os.path.join(模型根,资产锁['tokens']['name']),
            'vad':配置['vadModelPath'] or os.path.join(配置['dataRoot'],'models','silero',资产锁['vad']['name']),
            'worker':os.path.join(os.path.dirname(__file__),'工作者.py'),
        }
        return {'lock':资产锁,'modelRoot':模型根,'paths':路径}

    @staticmethod
    def 校验运行时(配置:dict,路径:dict,资产锁:dict)->bool:
        '托管文件必须对得上钉死的大小与哈希'
        for 资产路径 in (路径['model'],路径['tokens'],路径['vad']):
            if not os.path.exists(资产路径):
                return False
        待核=[]
        if 配置['modelDirectory'] is None:
            待核.append((路径['model'],资产锁['models'][配置['precision']]))
            待核.append((路径['tokens'],资产锁['tokens']))
        if 配置['vadModelPath'] is None:
            待核.append((路径['vad'],资产锁['vad']))
        for 文件路径,资产 in 待核:
            if not 运行时准备工具.匹配资产(文件路径,资产):
                return False
        return True
