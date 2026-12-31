'加载 Office 技能之后，模型才能渲染、转换和重算。套件缺失时已准入的调用以 unavailable 失败'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查,Annotated
lazy from pydantic import BaseModel,ConfigDict,Field,field_validator
lazy from ...内核.工具 import 工具参数错误,工具未找到错误,线上键
lazy from ..office套件 import 套件错误
lazy from .内容 import 文档内容工具
lazy from .格式 import (
    输出格式,
    重算格式,
    转换输出,
    文档参数工具,
    技能名形态,
)
lazy from . import 内容,格式
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话,会话事件
    from ...内核.工具 import 工具执行
    from ..office套件 import 套件
__all__=['工具_文档插件','工具文档配置']

缺省技能=('office',)
工具名=('document_render','document_convert','document_recalculate')
旧工具名=('office_render','office_convert','office_recalculate')#重命名前记录的会话仍要恢复
图像媒体=('image/png','image/jpeg','image/webp')

渲染参数={
    'input':{'type':'string','required':True,'description':'doc、docx、odt、xls、xlsx、ods、ppt、pptx、odp 或 pdf 的路径；不会被修改。'},
    'pages':{'type':'array','items':{'type':'integer'},'description':'互异的从 1 起算的页或幻灯片；省略则全部。电子表格改用 sheet 和 range。'},
    'sheet':{'type':'string','description':'工作表的准确名称；省略则渲染每张可见工作表。'},
    'range':{'type':'string','description':'A1 区域，例如 A1:H40；需要 sheet。省略则用已使用区域。'},
    'dpi':{'type':'integer','description':'分辨率，24 到 600；默认 144。'},
}
转换参数={
    'input':{'type':'string','required':True,'description':'doc、docx、odt、xls、xlsx、ods、ppt、pptx 或 odp 的路径；不会被修改。'},
    'format':{'type':'string','required':True,'enum':输出格式,'description':'Word：pdf、docx、odt、txt。Excel：pdf、xlsx、ods、csv。PowerPoint：pdf、pptx、odp。'},
    'sheet':{'type':'string','description':'仅 CSV 使用的工作表准确名称；工作簿有多张表时必填。'},
}
重算参数={
    'input':{'type':'string','required':True,'description':'xls、xlsx 或 ods 工作簿的路径；不会被修改。'},
    'format':{'type':'string','required':True,'enum':重算格式,'description':'输出工作簿格式。'},
}
参数名={
    'document_render':tuple(渲染参数),
    'document_convert':tuple(转换参数),
    'document_recalculate':tuple(重算参数),
}
缺失字体模式={'type':'array','required':True,'items':{'type':'string'}}
图像模式={
    'type':'object',
    'additionalProperties':False,
    'properties':{
        'page':{'type':'integer'},
        'sheet':{'type':'string'},
        'range':{'type':'string'},
        'attachmentId':{'type':'string','required':True},
        'mediaType':{'type':'string','enum':图像媒体,'required':True},
        'bytes':{'type':'integer','required':True},
        'width':{'type':'integer','required':True},
        'height':{'type':'integer','required':True},
        'originalDimensions':{
            'type':'object',
            'additionalProperties':False,
            'properties':{
                'width':{'type':'integer','required':True},
                'height':{'type':'integer','required':True},
            },
        },
    },
}

class 工具文档配置(BaseModel):
    '激活技能和单次渲染上限。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    激活技能:tuple[str,...]=Field(缺省技能,alias='activationSkills',min_length=1,description='加载哪些技能后放开这三个工具')
    最大图片数:int=Field(20,alias='maxImages',ge=1,le=10000,description='一次渲染最多几张图')
    最大图片像素:int=Field(8388608,alias='maxImagePixels',ge=1,le=16777216,description='单张图的像素上限')
    最大图片边长:int=Field(8192,alias='maxImageDimension',ge=1,le=16777216,description='单张图的边长上限')
    最大图片字节:int=Field(32*1024*1024,alias='maxImageBytes',ge=1,description='单张图的字节上限')

    @field_validator('激活技能')
    @classmethod
    def 核对技能名(类,待验:tuple)->tuple:
        '技能名是小写短横线'
        for 名 in 待验:
            if 技能名形态.fullmatch(名) is None:
                raise ValueError('activationSkills 必须是非空的技能名')
        return 待验

class 文档工具准入工具:
    '判断本轮是否已激活文档工具，并现取 Office 套件'

    @staticmethod
    def 已激活(已标记:set,智能体:object)->bool:
        '这一轮加载过技能，或请求头里已经带着当前或重命名前的工具名'
        if 智能体 is None:
            return False
        if 智能体 in 已标记:
            return True
        头=智能体.session.请求头()
        if type(头) is not dict or 'tools' not in 头:
            return False
        工具=头['tools']
        if not isinstance(工具,list):
            return False
        认=工具名+旧工具名
        for 项 in 工具:
            if type(项) is dict and 'name' in 项 and 项['name'] in 认:
                return True
        return False

    @staticmethod
    def 要求套件(上下文:上下文)->套件:
        '每次调用现取。没有服务就按套件缺失拒绝'
        套件=上下文.获取服务('officeKit',False)
        if 套件 is None:
            raise 套件错误('文档转换器不可用。')
        return 套件


class 文档渲染出口工具:
    '把转换或重算结果交给模型'

    @staticmethod
    def 渲染文件(_参数:object,值:dict)->list:
        '转换或重算结果交给模型'
        动词='已转换' if 值['operation']=='convert' else '已重算'
        if 'pageCount' not in 值 or 值['pageCount'] is None:
            页=''
        else:
            页='，'+str(值['pageCount'])+' 页'
        return [{'type':'text','text':动词+' '+值['path']+' 为 '+值['format']+'（'+str(值['bytes'])+' 字节'+页+'）：'+值['file']+'\n'
            +'请立刻用 shell 把这个临时文件复制到目标位置；保留期过后或为腾出空间时它可能被删除，本对话结束时也会删除。'+文档内容工具.字体行(值['missingFonts'])}]



class 工具_文档插件:
    '三个工具一起登记。没加载技能时执行直接拒绝'
    依赖=['tools','fs','workingDirectory','agents']
    Config=工具文档配置

    def __init__(自身,上下文:上下文,配置值:工具文档配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '技能加载或用户以技能调用发消息时记住智能体，再登记三个工具'
        #技能成功，或用户消息来自清单里的技能，就记住这个智能体
        上下文=自身.上下文
        配置值=自身.配置值
        技能=set(配置值.激活技能)
        已标记=set()

        def 工具结果(派发对象:object,执行:工具执行,结果:dict):
            'skill 成功且名字在清单里，就记住这个智能体'
            if 执行.智能体 is None or 执行.工具名!='skill' or 结果.get('isError'):
                return
            参数=执行.参数
            if isinstance(参数,dict) and isinstance(参数.get('name'),str) and 参数['name'] in 技能:
                已标记.add(执行.智能体)

        def 会话事件(派发对象:object,会话:会话,事件:会话事件):
            '用户以技能调用发出消息时同样准入'
            if 事件.类型!='user/message':
                return
            数据=事件.数据
            来源=数据.get('source') if isinstance(数据,dict) else None
            if not isinstance(来源,dict) or 来源.get('kind')!='skill-invocation' or 来源.get('name') not in 技能:
                return
            智能体=上下文.agents.获取(会话.id)
            if 智能体 is not None and 智能体.session is 会话:
                已标记.add(智能体)

        def 拆除智能体(派发对象:object,载荷:object):
            '智能体拆掉后丢掉标记'
            智能体=载荷.get('agent') if isinstance(载荷,dict) else None
            if 智能体 in 已标记:
                已标记.remove(智能体)

        上下文.监听('tools/result',工具结果)
        上下文.监听('session/event',会话事件)
        上下文.监听('agent/disposed',拆除智能体)
        #渲染、转换、重算都先核对技能和参数，再交给套件
        def 渲染渲染(_参数:object,值:dict)->list:
            '渲染结果交给模型'
            数量=len(值['images'])
            块=[{
                'type':'text',
                'text':'已渲染 '+值['path']+' 的 '+str(数量)+' 张图片（文档共 '+str(值['pageCount'])+' 张），分辨率 '+str(值['dpi'])+' DPI。'+文档内容工具.字体行(值['missingFonts']),
            }]
            for 图像 in 值['images']:
                if 'page' in 图像 and 图像['page'] is not None:
                    位置文本='第 '+str(图像['page'])+' 页'
                elif 'sheet' not in 图像 or 图像['sheet'] is None:
                    位置文本='图片'
                elif 'range' not in 图像 or 图像['range'] is None:
                    位置文本='工作表 "'+图像['sheet']+'"'
                else:
                    位置文本='工作表 "'+图像['sheet']+'" '+图像['range']
                块.append({'type':'text','text':位置文本+': '+str(图像['width'])+'x'+str(图像['height'])+' px'})
                附件={
                    'attachmentId':图像['attachmentId'],
                    'mediaType':图像['mediaType'],
                    'bytes':图像['bytes'],
                    'width':图像['width'],
                    'height':图像['height'],
                }
                if 图像.get('originalDimensions') is not None:
                    附件['originalDimensions']=dict(图像['originalDimensions'])
                块.append({'type':'image','attachment':附件})
            return 块

        @上下文.tools.登记(名称='doc_render',描述='把文档页面、幻灯片或工作表区域渲染成你可以查看的图片。',渲染=渲染渲染)
        def 渲染(
            路径:Annotated[str,线上键('input'),'doc、docx、odt、xls、xlsx、ods、ppt、pptx、odp 或 pdf 的路径；不会被修改。'],
            页码:Annotated[list|None,线上键('pages'),'互异的从 1 起算的页或幻灯片；省略则全部。电子表格改用 sheet 和 range。']=None,
            工作表:Annotated[str|None,线上键('sheet'),'工作表的准确名称；省略则渲染每张可见工作表。']=None,
            区域:Annotated[str|None,线上键('range'),'A1 区域，例如 A1:H40；需要 sheet。省略则用已使用区域。']=None,
            分辨率:Annotated[int|None,线上键('dpi'),'分辨率，24 到 600；默认 144。']=None,
            *,
            执行,
        )->dict:
            '渲染前核对参数和技能'
            if not 文档工具准入工具.已激活(已标记,执行.智能体):
                raise 工具未找到错误('document_render')
            参数={'input':路径}
            if 页码 is not None:
                参数['pages']=页码
            if 工作表 is not None:
                参数['sheet']=工作表
            if 区域 is not None:
                参数['range']=区域
            if 分辨率 is not None:
                参数['dpi']=分辨率
            文档参数工具.检查参数名('document_render',参数,参数名)
            族=文档参数工具.输入族('render',路径)
            if 'pages' in 参数 and 参数['pages'] is not None:
                页=参数['pages']
                if 族=='spreadsheet':
                    raise 工具参数错误(['pages 不适用于电子表格；请改用 sheet 和 range'])
                if len(页)==0 or len(set(页))!=len(页) or any((type(号) is not int) or 号<1 for 号 in 页):
                    raise 工具参数错误(['pages 必须列出互异的、从 1 起算的页码'])
            if 族!='spreadsheet' and 参数.get('sheet') is not None:
                raise 工具参数错误(['sheet 只适用于电子表格'])
            if 参数.get('range') is not None and 参数.get('sheet') is None:
                raise 工具参数错误(['range 需要 sheet'])
            if 参数.get('sheet') is not None and 参数['sheet'].strip()=='':
                raise 工具参数错误(['sheet 必须是工作表的准确名称'])
            if 'dpi' in 参数 and 参数['dpi'] is not None:
                分辨率=参数['dpi']
                if type(分辨率) is not int or 分辨率<24 or 分辨率>600:
                    raise 工具参数错误(['dpi 必须是 24 到 600 的整数'])
            return 文档工具准入工具.要求套件(上下文).渲染图片(参数)

        @上下文.tools.登记(名称='doc_convert',描述='把文档转换成另一种格式。返回临时文件，再用 shell 复制到目标位置。',渲染=文档渲染出口工具.渲染文件)
        def 转换(
            路径:Annotated[str,线上键('input'),'doc、docx、odt、xls、xlsx、ods、ppt、pptx 或 odp 的路径；不会被修改。'],
            格式:Annotated[str,线上键('format'),'Word：pdf、docx、odt、txt。Excel：pdf、xlsx、ods、csv。PowerPoint：pdf、pptx、odp。'],
            工作表:Annotated[str|None,线上键('sheet'),'仅 CSV 使用的工作表准确名称；工作簿有多张表时必填。']=None,
            *,
            执行,
        )->dict:
            '转换前核对参数和技能'
            if not 文档工具准入工具.已激活(已标记,执行.智能体):
                raise 工具未找到错误('document_convert')
            参数={'input':路径,'format':格式}
            if 工作表 is not None:
                参数['sheet']=工作表
            文档参数工具.检查参数名('document_convert',参数,参数名)
            族=文档参数工具.输入族('convert',路径)
            接受=转换输出[族]
            if 参数['format'] not in 接受:
                raise 工具参数错误(['不能把 "'+参数['input']+'" 转换为 '+参数['format']+'：此文件可转换为 '+', '.join(接受)])
            if 参数.get('sheet') is not None and 参数['format']!='csv':
                raise 工具参数错误(['sheet 只适用于 CSV 转换'])
            if 参数.get('sheet') is not None and 参数['sheet'].strip()=='':
                raise 工具参数错误(['sheet 必须是工作表的准确名称'])
            if 格式 not in 输出格式:
                raise 工具参数错误([f'不能转换为 {格式}'])
            return 文档工具准入工具.要求套件(上下文).转换(参数)

        @上下文.tools.登记(名称='doc_recalc',描述='重算电子表格公式。返回临时工作簿，再用 shell 复制到目标位置。',渲染=文档渲染出口工具.渲染文件)
        def 重算(
            路径:Annotated[str,线上键('input'),'xls、xlsx 或 ods 工作簿的路径；不会被修改。'],
            格式:Annotated[str,线上键('format'),'输出工作簿格式。'],
            *,
            执行,
        )->dict:
            '重算前核对参数和技能'
            if not 文档工具准入工具.已激活(已标记,执行.智能体):
                raise 工具未找到错误('document_recalculate')
            参数={'input':路径,'format':格式}
            文档参数工具.检查参数名('document_recalculate',参数,参数名)
            文档参数工具.输入族('recalculate',路径)
            if 格式 not in 重算格式:
                raise 工具参数错误([f'不能重算为 {格式}'])
            return 文档工具准入工具.要求套件(上下文).重算(参数)

        return 渲染,转换,重算

default=工具_文档插件
