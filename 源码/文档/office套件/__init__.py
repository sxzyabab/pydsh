'宿主上的 Office 套件。内建纯 Python 转换器，渲染、转换与重算在进程内完成'
from __future__ import annotations
lazy import os,shutil
lazy from uuid import uuid4 as 生成标识
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...工具.主目录路径 import 主目录路径工具
lazy from pydantic import BaseModel,ConfigDict,Field,field_validator,model_validator
lazy from ...依赖.cordis import 服务
lazy from ...依赖 import libreoffice_kit
lazy from ...附件.附件 import 保存图像附件
lazy from .异常 import 套件错误
lazy from .定位 import 套件定位
lazy from ...工具.超时 import 定时器延迟上限毫秒
lazy from ...存储.临时目录 import 临时目录工具
lazy from . import 异常,定位
if 仅类型检查:
    from ...依赖.cordis import 上下文
__all__=['办公套件插件','套件','套件配置','套件错误']

安装提示=''

class 套件配置(BaseModel):
    '并发、字体和输出目录。加载前校验，不在调用时补默认'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    最大并发转换:int=Field(2,alias='maxConcurrentConversions',ge=1,description='同时最多几份转换')
    最大排队作业:int=Field(8,alias='maxQueuedJobs',ge=1,description='排队作业的上限')
    最大读者数:int=Field(32,alias='maxReaders',ge=1,description='同时最多几个读者')
    最大来源字节:int=Field(104857600,alias='maxSourceBytes',ge=1,description='一份来源的字节预算')
    最大后台转换:int=Field(1,alias='maxBackgroundConversions',ge=0,description='后台转换的并发上限')
    最大缓存条数:int=Field(8,alias='maxCachedEntries',ge=1,description='缓存条数上限')
    最大缓存字节:int=Field(134217728,alias='maxCachedBytes',ge=1,description='缓存占用的字节上限')
    最大来源条数:int=Field(64,alias='maxSourceEntries',ge=1,description='一份来源里最多几条')
    输出目录:str=Field(default_factory=lambda:主目录路径工具.主目录路径('办公套件','输出'),alias='outputDirectory',description='输出文件目录，必须是绝对路径')
    输出保留毫秒:int=Field(24*60*60*1000,alias='outputRetentionMs',ge=1,le=定时器延迟上限毫秒,description='输出文件的保留时长')
    最大输出库字节:int=Field(512*1024*1024,alias='maxOutputStoreBytes',ge=1,description='输出库的字节上限')
    超时毫秒:int=Field(60000,alias='timeoutMs',ge=1,le=定时器延迟上限毫秒,description='一次转换的墙钟上限')
    最大输入字节:int=Field(50*1024*1024,alias='maxInputBytes',ge=1,description='单份输入的字节上限')
    最大输出字节:int=Field(100*1024*1024,alias='maxOutputBytes',ge=1,description='单份输出的字节上限')
    最大图像分辨率:int=Field(192,alias='maxImageResolution',ge=1,le=定时器延迟上限毫秒,description='渲染图像的分辨率上限')
    最大归档条数:int=Field(10000,alias='maxArchiveEntries',ge=1,description='归档里的条数上限')
    最大解压字节:int=Field(250*1024*1024,alias='maxUncompressedBytes',ge=1,description='解压后的字节上限')
    字体目录:tuple[str,...]|None=Field(None,alias='fontDirectories',description='额外的字体目录，每项必须是绝对路径')
    最大字体文件数:int=Field(20000,alias='maxFontFiles',ge=1,description='最多加载几个字体文件')
    最大字体文件字节:int=Field(256*1024*1024,alias='maxFontFileBytes',ge=1,description='单个字体文件的字节上限')
    最大已加载字体字节:int=Field(512*1024*1024,alias='maxLoadedFontBytes',ge=1,description='已加载字体的字节上限')

    @field_validator('输出目录')
    @classmethod
    def 核对输出目录(类,待验:str)->str:
        '输出目录必须是绝对路径'
        if not os.path.isabs(待验):
            raise ValueError('outputDirectory 必须是绝对路径。')
        return 待验

    @field_validator('字体目录')
    @classmethod
    def 核对字体目录(类,待验:tuple|None)->tuple|None:
        '每一项都必须是绝对路径'
        if 待验 is None:
            return None
        for 路径 in 待验:
            if not os.path.isabs(路径):
                raise ValueError('fontDirectories 必须包含绝对路径。')
        return 待验

    @model_validator(mode='after')
    def 核对来源预算(自身)->套件配置:
        '来源字节预算不得小于单文件上限'
        if 自身.最大来源字节<自身.最大输入字节:
            raise ValueError('maxSourceBytes 不得小于 maxInputBytes。')
        return 自身

class 套件错误工具:
    '把转换器错误转成套件错误'

    @staticmethod
    def 转成套件错误(错误:libreoffice_kit.转换错误)->套件错误:
        '把转换器错误转成套件错误，保留分类'
        return 套件错误(str(错误),错误,错误.类别)


class 套件(服务):
    '渲染、转换和重算。进程内纯 Python 引擎提供全部能力'
    依赖=['fs','session']

    def __init__(自身,上下文:上下文,配置值:套件配置):
        '记下配置并创建转换器'
        super().__init__(上下文,'officeKit')
        自身.配置=配置值
        自身.世代=str(生成标识())#这一代的身份
        自身._报过=set()
        选项=libreoffice_kit.转换选项(
            超时毫秒=配置值.超时毫秒,
            最大输入字节=配置值.最大输入字节,
            最大输出字节=配置值.最大输出字节,
            最大图像分辨率=配置值.最大图像分辨率,
            最大归档条数=配置值.最大归档条数,
            最大解压字节=配置值.最大解压字节,
        )
        自身.转换器=libreoffice_kit.创建转换器(选项)

    def _缺失(自身,消息:str,原因:object)->套件错误:
        '同一种说明在这一代里只记一次'
        键=消息+' '+str(原因)
        if 键 not in 自身._报过:
            自身._报过.add(键)
            自身.ctx.日志.错误(消息,原因)
        return 套件错误(消息+' '+安装提示,原因)

    def _要求套件(自身):
        '确认内建转换器可用'
        位置=套件定位('可用',None)
        if 位置.种类!='可用':
            raise 自身._缺失('未安装 LibreOffice Kit。',位置.错误)

    def _读入路径(自身,请求:dict)->str:
        '取出输入路径并转成绝对路径'
        路径=请求.get('input')
        if not isinstance(路径,str) or 路径.strip()=='':
            raise 套件错误('缺少输入文件路径。',类别='invalid-document')
        return os.path.abspath(路径)

    def _临时输出路径(自身,临时目录:str,格式:str)->str:
        '在临时目录里拼一个尚不存在的输出路径'
        return os.path.join(临时目录,'output.'+格式)

    def _保存输出(自身,输入路径:str,格式:str,数据:bytes)->str:
        '把转换结果放进输出目录，重名时加短标识'
        目录=自身.配置.输出目录
        os.makedirs(目录,exist_ok=True)
        名字=os.path.splitext(os.path.basename(输入路径))[0]+'.'+格式
        目标=os.path.join(目录,名字)
        if os.path.exists(目标):
            目标=os.path.join(目录,os.path.splitext(名字)[0]+'-'+生成标识().hex[:8]+'.'+格式)
        with open(目标,'wb') as 文件:
            文件.write(数据)
        return 目标

    def 转换(自身,请求:object):
        '把已授权的 Office 字节转成目标格式并放进输出目录'
        自身._要求套件()
        if not isinstance(请求,dict):
            raise 套件错误('转换请求必须是字典。',类别='invalid-document')
        格式=请求.get('format')
        if not isinstance(格式,str) or 格式=='':
            raise 套件错误('缺少目标格式。',类别='invalid-document')
        路径=自身._读入路径(请求)
        临时目录=临时目录工具.开临时目录('office')
        try:
            临时输出=自身._临时输出路径(临时目录,格式)
            try:
                结果=自身.转换器.转换(libreoffice_kit.转换请求(路径,临时输出,请求.get('sheet')))
            except libreoffice_kit.转换错误 as 错误:
                raise 套件错误工具.转成套件错误(错误) from 错误
            with open(临时输出,'rb') as 文件:
                数据=文件.read()
            目标=自身._保存输出(路径,格式,数据)
        finally:
            shutil.rmtree(临时目录,ignore_errors=True)
        return {
            'operation':'convert','path':路径,'format':格式,'file':目标,'bytes':len(数据),
            'pageCount':结果.页数,'missingFonts':list(结果.缺失字体),
        }

    def 渲染图片(自身,请求:object):
        '按页、幻灯片或工作表区域渲染 PNG 并保存为附件'
        自身._要求套件()
        if not isinstance(请求,dict):
            raise 套件错误('渲染请求必须是字典。',类别='invalid-document')
        路径=自身._读入路径(请求)
        页码=请求.get('pages')
        分辨率=请求.get('dpi')
        if 分辨率 is None:
            分辨率=144
        if not isinstance(分辨率,int) or isinstance(分辨率,bool):
            raise 套件错误('dpi 必须是整数。',类别='invalid-document')
        临时目录=临时目录工具.开临时目录('office')
        try:
            图片目录=os.path.join(临时目录,'images')
            try:
                结果=自身.转换器.渲染图片(libreoffice_kit.图片请求(
                    路径,图片目录,页码,请求.get('sheet'),请求.get('range'),分辨率,
                ))
            except libreoffice_kit.转换错误 as 错误:
                raise 套件错误工具.转成套件错误(错误) from 错误
            附件=自身.ctx.获取服务('attachments',False)
            if 附件 is None:
                raise 套件错误('渲染图像需要附件服务，但当前没有加载。',类别='unavailable')
            图像列表=[]
            原文件名=os.path.splitext(os.path.basename(路径))[0]
            for 图 in 结果.图像:
                with open(图.路径,'rb') as 文件:
                    数据=文件.read()
                引用=附件.保存图像(保存图像附件(数据, 'image/png', 原文件名+'-'+str(图.序号)+'.png'))
                条目=引用.转字典()
                if 图.页 is not None:
                    条目['page']=图.页
                if 图.工作表 is not None:
                    条目['sheet']=图.工作表
                if 图.区域 is not None:
                    条目['range']=图.区域
                图像列表.append(条目)
        finally:
            shutil.rmtree(临时目录,ignore_errors=True)
        return {
            'operation':'render','path':路径,'pageCount':结果.总页数,'dpi':结果.分辨率,
            'missingFonts':list(结果.缺失字体),'renderer':'python','images':图像列表,
        }

    def 渲染(自身,工作区范围:object,路径:str,优先级:object):
        '按会话文件系统授权读一个文件再转 PDF'
        自身._要求套件()
        绝对路径=os.path.abspath(路径)
        临时目录=临时目录工具.开临时目录('office')
        try:
            临时输出=os.path.join(临时目录,'output.pdf')
            try:
                自身.转换器.渲染(libreoffice_kit.渲染请求(绝对路径,临时输出))
            except libreoffice_kit.转换错误 as 错误:
                raise 套件错误工具.转成套件错误(错误) from 错误
            with open(临时输出,'rb') as 文件:
                数据=文件.read()
            版本=str(os.stat(绝对路径).st_mtime_ns)
        finally:
            shutil.rmtree(临时目录,ignore_errors=True)
        return {
            'absolutePath':绝对路径,'version':版本,'offset':0,'eof':True,
            'bytes':len(数据),'data':数据,'missingFonts':[],'generation':自身.世代,
        }

    def 转换到(自身,请求:object):
        '转成指定格式并放进输出目录'
        return 自身.转换(请求)

    def 重算(自身,请求:object):
        '重算工作簿公式缓存并放进输出目录'
        自身._要求套件()
        if not isinstance(请求,dict):
            raise 套件错误('重算请求必须是字典。',类别='invalid-document')
        格式=请求.get('format')
        if not isinstance(格式,str) or 格式=='':
            raise 套件错误('缺少目标格式。',类别='invalid-document')
        路径=自身._读入路径(请求)
        临时目录=临时目录工具.开临时目录('office')
        try:
            临时输出=自身._临时输出路径(临时目录,格式)
            try:
                结果=自身.转换器.重算(libreoffice_kit.转换请求(路径,临时输出))
            except libreoffice_kit.转换错误 as 错误:
                raise 套件错误工具.转成套件错误(错误) from 错误
            with open(临时输出,'rb') as 文件:
                数据=文件.read()
            目标=自身._保存输出(路径,格式,数据)
        finally:
            shutil.rmtree(临时目录,ignore_errors=True)
        return {
            'operation':'recalculate','path':路径,'format':格式,'file':目标,'bytes':len(数据),
            'pageCount':None,'missingFonts':list(结果.缺失字体),
        }

    def 取世代(自身)->str:
        '这一代配置的身份'
        return 自身.世代

class 办公套件插件:
    '挂上套件服务。内建转换器不需要外部安装'
    依赖=['fs','session']
    可选依赖=['attachments']
    Config=套件配置

    def __init__(自身,上下文:上下文,配置值:套件配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '登记套件服务'
        套件(自身.上下文,自身.配置值)

default=办公套件插件
