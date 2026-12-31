'上游技能服务：按钉住的提交下载厂商技能文件，并登记入口技能'
from __future__ import annotations
lazy import os,re,threading,uuid
lazy from collections.abc import Callable as 可调用,Iterator as 迭代器,Mapping
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from pydantic import BaseModel,ConfigDict,Field,field_validator
lazy from ...依赖.cordis import 服务
lazy from ...工具.超时 import 定时器延迟上限毫秒
lazy from ...工具.主目录路径 import 主目录路径工具
lazy from ...技能.技能 import 技能,技能根,调用策略,捆绑排名,来源随包
lazy from .异常 import 上游技能错误
lazy from .归档 import 下载技能集,写入文件
lazy from . import 异常,归档
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '上游技能服务','上游技能错误','归档',
    '上游技能配置','上游技能集','上游技能登记','上游技能柄',
]

默认地址=['https://codeload.github.com']
默认超时=120000
钉前缀='skills-'
前言=re.compile(r'^---\r?\n([\s\S]*?)\r?\n---(?:\r?\n|$)')


@数据类(frozen=True)
class 上游技能集:
    '钉住的上游技能文件'
    仓库:str
    提交:str
    目录:str
    排除:tuple
    许可:str
    字节数:int
    摘要:str


@数据类(frozen=True)
class 上游技能登记:
    '一个插件交给上游技能服务的登记'
    名称:str
    入口:str
    集合:上游技能集
    技能目录:str|None=None


@数据类(frozen=True)
class 上游技能柄:
    '登记后交回的目录与状态'
    目录:str
    状态:object
    观察:object
    重试:object
    拆除:object


@数据类(frozen=True)
class 入口技能:
    '入口 SKILL.md 读出的名称、描述与正文'
    名称:str
    描述:str
    正文:str


class 上游技能配置(BaseModel):
    '下载前缀与超时。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    地址:tuple[str,...]=Field(默认地址,alias='skillsUrls',min_length=1,description='按序尝试的下载前缀')
    超时毫秒:int=Field(默认超时,alias='skillsTimeoutMs',ge=1,le=定时器延迟上限毫秒,description='一次下载的墙钟上限')

    @field_validator('地址')
    @classmethod
    def 核对地址(类,待验:tuple)->tuple:
        '每一项都要能拼下载地址'
        for 一项 in 待验:
            if not 一项.startswith('https://') or any(字符 in 一项 for 字符 in ' ?#@'):
                raise ValueError(f'skillsUrls：{一项} 不是不含凭据、查询或片段的 HTTPS URL')
        return 待验


def 读入口(登记项:上游技能登记)->入口技能:
    '从入口 SKILL.md 读 name、description、正文'
    原始=open(登记项.入口,encoding='utf-8').read()
    匹配=前言.match(原始)
    if 匹配 is None:
        raise 上游技能错误(f'{登记项.名称}：{登记项.入口} 需要带技能名和描述的 YAML frontmatter')
    元={}
    for 一行 in 匹配.group(1).splitlines():
        if ':' in 一行:
            键名,取值=一行.split(':',1)
            元[键名.strip()]=取值.strip().strip('"').strip("'")
    名=元['name'] if 'name' in 元 else None
    描述=元['description'] if 'description' in 元 else None
    if not isinstance(名,str) or not 名 or not isinstance(描述,str) or not 描述:
        raise 上游技能错误(f'{登记项.名称}：{登记项.入口} 需要技能名和描述')
    return 入口技能(名,描述,原始[匹配.end():].strip())


class 上游技能提供方(Mapping):
    '''入口技能在钉住目录到位后才出现。

    与 技能库 同一个形状（名字 → 技能），区别是它的「目录」要先把上游文件下下来，
    所以状态比一个普通目录多：在下、已剪。
    '''
    def __init__(自身,登记项:上游技能登记,配置值:上游技能配置,控制:object,日志:object,配置档:object=None):
        自身.提供方名=登记项.名称
        自身.来源=来源随包
        自身.排名=捆绑排名
        自身.登记项=登记项
        自身.配置=配置值
        自身.控制=控制
        自身.日志=日志
        自身.监听表=set()
        自身.在下=False
        自身.已剪=False
        钉=钉前缀+登记项.集合.摘要[:16]
        技能目录=登记项.技能目录
        自身.钉目录=None
        if 技能目录 is not None:
            自身.目录=os.path.abspath(技能目录)
            if not os.path.isdir(自身.目录):
                raise 上游技能错误(f'{自身.提供方名}：skillsDir {技能目录} 不是目录')
        elif 配置档 is None:
            自身.目录=主目录路径工具.缓存路径(自身.提供方名,钉)
        else:
            家=配置档.home if hasattr(配置档,'home') else 配置档['home']
            档名=配置档.name if hasattr(配置档,'name') else 配置档['name']
            自身.钉目录=os.path.join(家,自身.提供方名,档名)
            自身.目录=os.path.join(自身.钉目录,钉)
        入口=读入口(登记项)
        自身.正文=入口.正文
        自身.候选=技能(
            名字=入口.名称,
            描述=入口.描述,
            正文=入口.正文,
            调用=调用策略(True,True),
        )

    #============================== 映射协议 ==============================
    def __iter__(自身)->迭代器:
        '目录到位才有这一条'
        return iter((自身.候选.名字,)) if 自身.已安装() else iter(())

    def __len__(自身)->int:
        '目录到位算一条，否则零条'
        return 1 if 自身.已安装() else 0

    def __contains__(自身,名字:object)->bool:
        '只认入口那一条，且目录必须到位'
        return 名字==自身.候选.名字 and 自身.已安装()

    def __getitem__(自身,名字:str)->技能:
        '目录没到位或名字对不上都抛 KeyError'
        if 名字!=自身.候选.名字 or not 自身.已安装():
            raise KeyError(名字)
        return 自身.候选

    #============================== 注册表要的两个方法 ==============================
    def 记录表(自身,工作目录:str|None)->tuple:
        '目录到位就交一条，否则空表且完整（还没装完不算发现失败）'
        if not 自身.已安装():
            return (),True
        return ((自身.候选,技能根(自身.目录,自身.来源,自身.排名)),),True

    def 获取(自身,名字:str,工作目录:str|None)->技能|None:
        '按名字取'
        try:
            return 自身[名字]
        except KeyError:
            return None


    def 当前状态(自身)->str:
        if 自身.在下:
            return 'downloading'
        return 'installed' if 自身.已安装() else 'failed'

    def 已安装(自身)->bool:
        return os.path.isdir(自身.目录)

    def 观察(自身,监听:可调用)->可调用:
        自身.监听表.add(监听)
        def 停():
            自身.监听表.discard(监听)
        return 停

    def 重试(自身):
        if 自身.当前状态()!='failed' or 自身.登记项.技能目录 is not None:
            return
        自身.在下=True
        自身._通知()
        def 后台():
            try:
                自身._安装()
                自身.控制()
            except Exception as 错误:
                if 自身.已安装():
                    自身.控制()
                elif 自身.日志 is not None:
                    自身.日志.警告(f'{自身.提供方名}：上游技能不可用：{错误}')
            finally:
                自身.在下=False
                自身._通知()
                自身.修剪()
        threading.Thread(target=后台,daemon=True).start()

    def 修剪(自身):
        '已安装后删掉同一缓存里被这次 pin 替换的旧目录'
        if 自身.钉目录 is None or 自身.已剪 or not 自身.已安装():
            return
        自身.已剪=True
        当前=os.path.basename(自身.目录)
        try:
            for 名 in os.listdir(自身.钉目录):
                if 名!=当前 and 名.startswith(钉前缀):
                    路径=os.path.join(自身.钉目录,名)
                    if os.path.isdir(路径):
                        for 根,目录表,文件表 in os.walk(路径,topdown=False):
                            for 文件 in 文件表:
                                os.remove(os.path.join(根,文件))
                            for 目录 in 目录表:
                                os.rmdir(os.path.join(根,目录))
                        os.rmdir(路径)
        except OSError as 错误:
            if 自身.日志 is not None:
                自身.日志.警告(f'{自身.提供方名}：无法删除此钉住所替换的上游技能：{错误}')

    def _安装(自身):
        def 警告(消息:str,错误:object):
            if 自身.日志 is not None:
                自身.日志.警告(f'{自身.提供方名}：{消息}：{错误}')
        文件=下载技能集(自身.登记项.集合,自身.配置.地址,自身.配置.超时毫秒,警告)
        暂存=os.path.join(os.path.dirname(自身.目录),'.'+os.path.basename(自身.目录)+'-'+str(uuid.uuid4()))
        os.makedirs(暂存,exist_ok=True)
        try:
            写入文件(文件,暂存)
            try:
                os.rename(暂存,自身.目录)
            except OSError:
                if not 自身.已安装():
                    raise
        finally:
            if os.path.isdir(暂存):
                for 根,目录表,文件表 in os.walk(暂存,topdown=False):
                    for 文件名 in 文件表:
                        os.remove(os.path.join(根,文件名))
                    for 目录名 in 目录表:
                        os.rmdir(os.path.join(根,目录名))
                try:
                    os.rmdir(暂存)
                except OSError:
                    pass

    def _通知(自身):
        状态=自身.当前状态()
        for 监听 in list(自身.监听表):
            监听(状态)


class 上游技能服务(服务):
    '各插件登记入口技能与钉住的上游文件'
    依赖=['skills']
    Config=上游技能配置

    def __init__(自身,上下文:上下文,配置值:上游技能配置):
        super().__init__(上下文,'upstreamSkills')
        自身.配置=配置值
        自身._拥有者=上下文

    def 登记(自身,登记项:上游技能登记)->上游技能柄:
        '登记入口技能并开始下载（除非 skillsDir 已给）'
        提供方=None
        def 构造(使失效:object)->上游技能提供方:
            nonlocal 提供方
            配置档=自身._拥有者.获取服务('profileContext',False)
            日志=自身._拥有者.日志
            提供方=上游技能提供方(登记项,自身.配置,使失效,日志,配置档)
            return 提供方
        拆除=自身._拥有者.skills.登记来源(构造)
        提供方.重试()
        提供方.修剪()
        return 上游技能柄(提供方.目录,提供方.当前状态,提供方.观察,提供方.重试,拆除)


class 上游技能插件:
    '挂上 upstreamSkills 服务'
    依赖=['skills']
    Config=上游技能配置

    def __init__(自身,上下文:上下文,配置值:上游技能配置):
        '记下上下文与已校验的配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上游技能服务(自身.上下文,自身.配置值)

default=上游技能插件
