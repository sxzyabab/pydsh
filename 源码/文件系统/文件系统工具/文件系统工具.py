'登记面向模型的读、读图、写、编辑与目录列举工具'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...依赖.schemastery import 布尔字段,数字字段
from ...内核.工具 import 工具定义工具
from ..文件系统 import 文件系统错误
from . import (
    写,
    沙箱,
    编辑,
    读取,
    读取图,
    读取渲染,
)
from .会话工作目录 import 会话目录工具
from .异常 import 工具文件系统错误,失败收成工具
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行

配置={
    'read':布尔字段(默认值=True),
    'readImage':布尔字段(默认值=True),
    'write':布尔字段(默认值=True),
    'edit':布尔字段(默认值=True),
    'listdir':布尔字段(默认值=True),
    'readLimit':数字字段(默认值=读取.读取行数上限),
    'readMaxLineLength':数字字段(默认值=读取渲染.读取最大行长),
    'readMaxBytes':数字字段(默认值=读取渲染.读取最大字节),
    'readStreamMinSize':数字字段(默认值=读取.流最小字节数),
}

__all__=['配置','文件系统工具插件']

class 正整数收取工具:
    '把配置里的行数与字节数收成正整数'

    @staticmethod
    def 收成正整数(参数名:str,参数值:object)->int:
        '配置里的行数和字节数必须是正整数'
        if isinstance(参数值,bool):
            raise 工具文件系统错误(f'tool-fs：{参数名} 必须是正整数')
        if isinstance(参数值,int) and 参数值>=1:
            return 参数值
        if isinstance(参数值,float) and 参数值.is_integer() and 参数值>=1:
            return int(参数值)
        raise 工具文件系统错误(f'tool-fs：{参数名} 必须是正整数')

class 列举工具:
    '登记 listdir 工具：目录直接子项、模型可见列表与调用卡片'

    @staticmethod
    def 应用列举工具(上下文:上下文,启用:bool=True):
        '登记 listdir 工具，列出目录直接子项。禁用时仍登记工具，调用返回明确错误。'
        def 段落文本(上下文元:dict)->str:
            '当前作用域看不见 listdir 或已禁用时不写提示'
            作用域=上下文元['scope'] if 'scope' in 上下文元 else None
            if not 启用 or 上下文.tools.获取('listdir',作用域) is None:
                return ''
            return '用 listdir 查看目录的直接子项，不递归；按模式找文件用 glob。'
        上下文.systemPrompt.段落({
            'name':'tool:listdir',
            'order':上下文.systemPrompt.获取段落顺序('TOOL_READ')+50,#排在 read 与 write 之间
            'text':段落文本,
        })
        def 渲染(参数:dict,结果值:dict)->list:
            '按 d/f 标记列出条目名称；空目录给出说明'
            条目列表=结果值['entries']
            if len(条目列表)==0:
                正文='（空目录）'
            else:
                行列表=[]
                for 条目 in 条目列表:
                    标记={'directory':'d','file':'f'}[条目['type']] if 条目['type'] in ('directory','file') else '?'
                    行列表.append(标记+'\t'+条目['name'])
                正文='\n'.join(行列表)
            return [{'type':'text','text':'<path>'+结果值['path']+'</path>\n<type>directory</type>\n<content>\n'+正文+'\n</content>'}]
        def 呈现元数据(_参数:dict,结果值:dict)->dict:
            '只留路径和条目摘要'
            return {'path':结果值['path'],'entries':结果值['entries']}
        def 执行(参数:dict,执行上下文:工具执行)->dict:
            '解析目录并列举直接子项'
            try:
                if not 启用:
                    raise 工具文件系统错误('listdir 工具已被禁用')
                路径=参数['path'] if 'path' in 参数 and 参数['path'] is not None else '.'
                if len(路径.strip())==0:
                    raise 工具文件系统错误('path 必须是非空字符串')
                目标=上下文.fs.解析(路径,会话目录工具.会话解析选项(上下文,执行上下文))
                条目列表=上下文.fs.列目录(目标)
                结果=[]
                for 子项 in 条目列表:
                    条目={'name':子项.名称,'type':子项.类型}
                    if 子项.大小 is not None:
                        条目['size']=子项.大小
                    结果.append(条目)
                return {'path':上下文.fs.进程路径(目标),'entries':结果}
            except (文件系统错误,工具文件系统错误) as 错误:
                失败收成工具.收成工具失败(错误)
        def 呈现调用(参数:dict)->dict:
            '调用卡片指向被列举的目录'
            路径=参数['path'] if 'path' in 参数 and 参数['path'] is not None else '.'
            return {'card':'generic','title':'列举 '+路径,'kind':'read','locations':[{'path':路径}]}
        def 并发安全(参数:dict)->bool:
            return True
        上下文.tools.登记(工具定义工具.定义工具({
            'name':'listdir',
            'description':'列出目录的直接子项，不递归。只返回一层条目及类型，不读取文件内容。',
            'parameters':{
                'path':{'type':'string','description':'要列举的目录路径。默认是会话工作区；相对路径相对它解析。'},
            },
            'output':{
                'schema':{
                    'type':'object',
                    'additionalProperties':False,
                    'properties':{
                        'path':{'type':'string','required':True},
                        'entries':{
                            'type':'array',
                            'required':True,
                            'items':{
                                'type':'object',
                                'additionalProperties':False,
                                'properties':{
                                    'name':{'type':'string','required':True},
                                    'type':{'type':'string','enum':['file','directory','other'],'required':True},
                                    'size':{'type':'integer'},
                                },
                            },
                        },
                    },
                },
                'render':渲染,
                'presentationMeta':呈现元数据,
            },
            'isConcurrencySafe':并发安全,
            'execute':执行,
            'presentCall':呈现调用,
        }))

class 文件系统工具插件:
    '注册读、写、编辑与列举目录。附件服务就绪后再注册读图'
    依赖=['tools','fs','systemPrompt','workingDirectory']
    可选依赖=['llm']#无 llm 时读图自己拒绝
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '按配置逐项登记读、读图、写、编辑与列举'
        上下文=自身.上下文
        配置值=自身.配置值
        行数=正整数收取工具.收成正整数('readLimit',配置值['readLimit'])
        最大行长=正整数收取工具.收成正整数('readMaxLineLength',配置值['readMaxLineLength'])
        最大字节=正整数收取工具.收成正整数('readMaxBytes',配置值['readMaxBytes'])
        流最小=正整数收取工具.收成正整数('readStreamMinSize',配置值['readStreamMinSize'])
        读取.读取工具.应用读取工具(上下文,{
            '行数':行数,
            '最大行长':最大行长,
            '最大字节':最大字节,
            '流最小字节数':流最小,
        },配置值['read'])
        if 配置值['readImage']:
            def 挂读图(图像上下文:上下文):
                '附件服务就绪后登记读图'
                读取图.读取图工具.应用读取图工具(图像上下文)
            上下文.依赖启动(['attachments'],挂读图)
        else:
            读取图.读取图工具.应用读取图工具(上下文,False)
        控制器=沙箱.文件系统沙箱控制器(上下文)
        写.写工具.应用写工具(上下文,控制器,配置值['write'],配置值['edit'])
        编辑.编辑工具.应用编辑工具(上下文,控制器,配置值['edit'])
        列举工具.应用列举工具(上下文,配置值['listdir'])

default=文件系统工具插件
