'钉住的 dws 发行：可执行文件与上游技能'
from __future__ import annotations
lazy import hashlib,io,os,re,sys,tarfile,uuid,zipfile
lazy from collections.abc import Callable as 可调用
lazy from urllib.request import urlopen
lazy from ...工具.主目录路径 import 主目录路径工具

__all__=['程序名','钉钉发行工具','钉住发行','dws发行']

程序名='dws'
技能文件=re.compile(r'^(?:multi/.+|LICENSE|NOTICE)$')
已发布=re.compile(r'^(?:dws|skill)-')
入口路径=os.path.join(os.path.dirname(__file__),'技能','dingtalk','SKILL.md')

class 钉钉发行工具:
    '钉住发行的可执行文件名与目录删除'

    @staticmethod
    def 可执行文件名(平台:str|None=None)->str:
        '按平台给出 dws 可执行文件名'
        if 平台 is None:
            平台=sys.platform
        return 程序名+('.exe' if 平台=='win32' else '')

    @staticmethod
    def _删树(路径:str):
        '删掉文件或整棵目录。路径不存在时什么也不做'
        if not os.path.exists(路径):
            return
        if os.path.isfile(路径) or os.path.islink(路径):
            os.remove(路径)
            return
        for 根,目录表,文件表 in os.walk(路径,topdown=False):
            for 名 in 文件表:
                os.remove(os.path.join(根,名))
            for 名 in 目录表:
                子=os.path.join(根,名)
                if os.path.islink(子):
                    os.remove(子)
                else:
                    os.rmdir(子)
        os.rmdir(路径)

钉住发行=frozendict({
    'version':'1.0.64',
    'archives':frozendict({
        'darwin-arm64':frozendict({'name':'dws-darwin-arm64.tar.gz','bytes':16333159,'sha256':'6a33ac7573343ba1cfb26ef126cfa1bdd17e126ddfdff49e450bae336107da23'}),
        'darwin-x64':frozendict({'name':'dws-darwin-amd64.tar.gz','bytes':17987992,'sha256':'c3c7cde614012ef217debaeb80b42857b0f49e2227bfd8d88718c7aff8718e26'}),
        'linux-arm64':frozendict({'name':'dws-linux-arm64.tar.gz','bytes':17654096,'sha256':'351504a475b60c51a7b4abeb1a79f4e8de8b2ce1f06f97e0a5791a996bfe29a9'}),
        'linux-x64':frozendict({'name':'dws-linux-amd64.tar.gz','bytes':18807746,'sha256':'68fd68effdb05c4f7af5771dfc7bf6c10d97d219b3fb992dc99165b198fddb32'}),
        'win32-x64':frozendict({'name':'dws-windows-amd64.zip','bytes':20453705,'sha256':'c037bd1a66d50d8427b446ae479e60b8548600f0b5296c0d90d97c8ab898bdd6'}),
    }),
    'skills':frozendict({'name':'dws-skills.zip','bytes':3260967,'sha256':'106999fc60c713aabbcf67fc183553d62feae210bf650a148ed38670468389de'}),
})

文件=钉钉发行工具.可执行文件名()

class dws发行:
    '定位或安装 dws 与入口技能根'
    def __init__(自身,选项:dict,日志:object=None,发行:dict|None=None):
        '没给目录时按平台钉住发行，指南在则组装技能根'
        #选项和钉住清单先记下
        if 发行 is None:
            发行=钉住发行
        自身.选项=选项
        自身.日志=日志
        自身.发行=发行
        自身.已剪=False
        自身.归档=None
        #有配置档就用它的缓存，否则用进程缓存
        配置档=选项.get('profile')
        if 配置档 is None:
            自身.自有=None
            缓存=主目录路径工具.缓存路径('dingtalk')
        else:
            家=配置档['home'] if isinstance(配置档,dict) else 配置档.home
            名=配置档['name'] if isinstance(配置档,dict) else 配置档.name
            自身.自有=主目录路径工具.缓存路径({'dshHome':家},'dingtalk',名)
            缓存=自身.自有
        #没给 binDir 就按平台选归档，否则目录里必须已有可执行文件
        if 选项.get('binDir') is None:
            平台=sys.platform+'-'+_架构()
            自身.归档=发行['archives'].get(平台)
            if 自身.归档 is None:
                raise RuntimeError('dingtalk：dws '+发行['version']+' 没有适用于 '+平台+' 的发行归档；请设置 binDir')
            自身.目录=os.path.join(缓存,'dws-'+发行['version']+'-'+平台)
        else:
            自身.目录=选项['binDir']
            if not 自身._可执行():
                raise RuntimeError('dingtalk：'+os.path.join(选项['binDir'],文件)+' 不可执行；请把 binDir 设为含有可执行文件 '+文件+' 的目录')
        #技能目录与入口摘要决定技能根，指南已在就组装
        if 选项.get('skillsDir') is None:
            自身.指南=os.path.join(缓存,'dws-skills-'+发行['version'])
        else:
            自身.指南=os.path.abspath(选项['skillsDir'])
            if not os.path.isdir(自身.指南):
                raise RuntimeError('dingtalk: skillsDir '+选项['skillsDir']+' is not a directory')
        自身.入口=open(入口路径,'rb').read()
        摘要=hashlib.sha256(自身.入口+b'\0'+自身.指南.encode('utf-8')).hexdigest()
        自身.技能根=os.path.join(缓存,'skill-'+摘要[:16])
        if os.path.exists(自身.指南):
            自身._组装()

    def 已安装(自身)->bool:
        return 自身._可执行() and os.path.exists(自身.指南) and 自身._已发布()

    def 安装(自身):
        '同步下载缺失的可执行与技能，再发布技能根'
        try:
            自身._准备()
        except Exception as 错误:
            if 自身.日志 is not None:
                try:
                    自身.日志.warn('dingtalk：无法安装 dws 及其技能：'+str(错误))
                except Exception:
                    pass#日志只是诊断出口；安装失败马上原样抛给调用方
            raise
        自身.修剪()

    def 修剪(自身):
        if 自身.自有 is None or 自身.已剪 or not 自身.已安装():
            return
        自身.已剪=True
        使用={os.path.abspath(自身.目录),自身.指南,自身.技能根}
        try:
            for 名 in os.listdir(自身.自有):
                路径=os.path.join(自身.自有,名)
                if 已发布.match(名) and os.path.abspath(路径) not in 使用:
                    钉钉发行工具._删树(路径)
        except Exception as 错误:
            if 自身.日志 is not None:
                try:
                    自身.日志.warn('dingtalk：无法删除本发行要替换的 dws 文件：'+str(错误))
                except Exception:
                    pass#日志只是诊断出口；删除失败本身已由上面的警告表达

    def _准备(自身):
        '缺可执行文件或技能指南时下载，然后组装技能根'
        if not 自身._可执行():
            if 自身.归档 is None:
                raise RuntimeError('dingtalk: '+os.path.join(自身.目录,文件)+' is not executable')
            数据=自身._下载(自身.归档)
            def 填充(暂存:str,目标:str):
                if 自身.归档['name'].endswith('.zip'):
                    _解压可执行(数据,目标)
                else:
                    包=os.path.join(暂存,自身.归档['name'])
                    open(包,'wb').write(数据)
                    with tarfile.open(包,'r:gz') as 档:
                        档.extractall(目标)
            自身._发布(自身.目录,自身._可执行,填充)
            if not 自身._可执行():
                raise RuntimeError('dingtalk: '+自身.归档['name']+' holds no executable '+文件)
        if not os.path.exists(自身.指南):
            if 自身.选项.get('skillsDir') is not None:
                raise RuntimeError('dingtalk: skillsDir '+自身.选项['skillsDir']+' is not a directory')
            数据=自身._下载(自身.发行['skills'])
            自身._发布(自身.指南,lambda:os.path.exists(自身.指南),lambda _暂,目标:_解压技能(数据,目标))
        自身._组装()

    def _可执行(自身)->bool:
        return os.path.isfile(os.path.join(自身.目录,文件))

    def _已发布(自身)->bool:
        return os.path.isfile(os.path.join(自身.技能根,'dingtalk','SKILL.md'))

    def _发布(自身,目录:str,已有:可调用,填充:可调用):
        暂存=os.path.join(os.path.dirname(目录),'.'+os.path.basename(目录)+'-'+str(uuid.uuid4()))
        目标=os.path.join(暂存,'out')
        os.makedirs(目标,exist_ok=True)
        try:
            填充(暂存,目标)
            if not 已有():
                钉钉发行工具._删树(目录)
                try:
                    os.rename(目标,目录)
                except OSError:
                    if not 已有():
                        raise
        finally:
            钉钉发行工具._删树(暂存)

    def _组装(自身):
        if 自身._已发布():
            return
        暂存=os.path.join(os.path.dirname(自身.技能根),'.'+os.path.basename(自身.技能根)+'-'+str(uuid.uuid4()))
        技能=os.path.join(暂存,'dingtalk')
        os.makedirs(技能,exist_ok=True)
        try:
            open(os.path.join(技能,'SKILL.md'),'wb').write(自身.入口)
            链=os.path.join(技能,'guides')
            try:
                os.symlink(自身.指南,链,target_is_directory=True)
            except OSError as 错误:
                raise RuntimeError('dingtalk：无法在 '+链+' 建立指南链接；请启用符号链接权限，或把 skillsDir 设在可写缓存旁') from 错误
            钉钉发行工具._删树(自身.技能根)
            try:
                os.rename(暂存,自身.技能根)
            except OSError:
                if not 自身._已发布():
                    raise
        finally:
            钉钉发行工具._删树(暂存)

    def _下载(自身,归档:dict)->bytes:
        失败=None
        for 基 in 自身.选项['releaseUrls']:
            网址=基.rstrip('/')+'/v'+自身.发行['version']+'/'+归档['name']
            try:
                return 自身._取归档(网址,归档)
            except Exception as 错误:
                失败=错误
                if 自身.日志 is not None:
                    try:
                        自身.日志.warn('dingtalk: downloading '+归档['name']+' from '+网址+' failed: '+str(错误))
                    except Exception:
                        pass#日志只是诊断出口；下载失败会继续试下一个来源
        raise RuntimeError('dingtalk：无法从任一发行 URL 下载 dws '+自身.发行['version']+' 的 '+归档['name']) from 失败

    def _取归档(自身,网址:str,归档:dict)->bytes:
        'HTTP 200，且长度和 sha256 与钉住发行一致才收下'
        超时=自身.选项['releaseTimeoutMs']/1000
        with urlopen(网址,timeout=超时) as 响应:
            长度=响应.headers.get('Content-Length')
            状态=getattr(响应,'status',None) or 响应.getcode()
            if 状态!=200 or 长度!=str(归档['bytes']):
                raise RuntimeError(网址+' returned HTTP '+str(状态)+' with '+(长度 or 'no')+' content length')
            数据=响应.read()
        if hashlib.sha256(数据).hexdigest()!=归档['sha256']:
            raise RuntimeError(网址+' 与钉住的 dws '+自身.发行['version']+' 的 '+归档['name']+' 不一致')
        return 数据

def _架构()->str:
    机=os.environ.get('PROCESSOR_ARCHITECTURE') or ''
    if sys.platform=='win32':
        return 'x64' if 机.upper() in ('AMD64','X86_64') or sys.maxsize>2**32 else 'x86'
    import platform
    机=platform.machine().lower()
    if 机 in ('x86_64','amd64'):
        return 'x64'
    if 机 in ('aarch64','arm64'):
        return 'arm64'
    return 机

def _解压可执行(数据:bytes,目标:str):
    with zipfile.ZipFile(io.BytesIO(数据)) as 档:
        if 文件 in 档.namelist():
            open(os.path.join(目标,文件),'wb').write(档.read(文件))

def _解压技能(数据:bytes,目标:str):
    with zipfile.ZipFile(io.BytesIO(数据)) as 档:
        for 名 in 档.namelist():
            if not 技能文件.match(名) or 名.endswith('/'):
                continue
            段=名.replace('multi/','').split('/')
            if any(s in ('','.','..') or '\\' in s for s in 段):
                raise RuntimeError('dingtalk：dws-skills.zip 含有不安全路径 '+名)
            路径=os.path.join(目标,*段)
            os.makedirs(os.path.dirname(路径),exist_ok=True)
            open(路径,'wb').write(档.read(名))
