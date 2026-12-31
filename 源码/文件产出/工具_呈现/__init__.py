'作用域工具：在所属会话中声明文件系统交付'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查,Annotated,NotRequired,TypedDict
lazy from dataclasses import dataclass as 数据类
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...内核.工具 import 工具执行,线上键
lazy from ...文件系统.文件系统 import 文件系统错误,路径不存在,解析选项
lazy from . import 异常,类型
lazy from .类型 import 呈现文件,呈现文件字段
lazy from .异常 import 呈现错误,收成呈现失败
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['呈现工具插件','呈现配置','呈现文件','呈现文件字段','呈现错误']


class 呈现配置(BaseModel):
    '呈现工具的配置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    最大文件:int=Field(8,alias='maxFiles',ge=1,description='每次调用最多声明几个文件')


class 呈现入参文件(TypedDict):
    '要声明为交付物的一个文件'
    path:str
    description:NotRequired[str]


@数据类(frozen=True)
class 呈现结果:
    'present 的输出：轮次号与已声明文件'
    轮次:int
    文件表:tuple

    def 转字典(自身)->dict:
        '写成线协议值'
        return {'turn':自身.轮次,'files':[项.转字典() for 项 in 自身.文件表]}


class 呈现工具插件:
    '登记 present 工具；成功的 tools/result 追加 deliverables/presented'
    依赖=['tools','fs','sessionProjections','workingDirectory']
    Config=呈现配置

    def __init__(自身,上下文:上下文,配置值:呈现配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        最大文件=自身.配置值.最大文件
        #执行上下文是字典，不能当弱引用键，所以按调用号暂存
        待定={}

        def 渲染(_文件列表:tuple,结果值:呈现结果)->list:
            '把结构化结果渲染成 Presented 路径行'
            行表=[]
            for 文件 in 结果值.文件表:
                行表.append('Presented '+文件.路径)#模型可见摘要，字面量不译
            return [{'type':'text','text':'\n'.join(行表)}]

        @上下文.tools.登记(名称='present_files',渲染=渲染)
        def 呈现(
            文件列表:Annotated[list[呈现入参文件],线上键('files'),'通常选最重要的 1-2 个交付物；每次调用最多 4 个。'],
            *,
            执行:工具执行,
        )->呈现结果:
            '''把已有文件声明为给用户的最终交付物。

            宿主可能要等本轮结束后才展示这些文件，所以要等文件定稿再调用。
            若用户需要更早查看，例如在等待答复的工具调用之前，就在消息里链接它们。
            当用户需要单独的文件时使用，尤其是 Office 文档、电子表格和幻灯片；
            最终回复已经够用时优先那样做。用户打开的是当前文件；内容不会被复制。
            '''
            #没有智能体或没有打开的轮次就拒绝
            智能体=执行.智能体
            if 智能体 is None:
                raise 呈现错误('present 需要一个智能体会话')
            边界=上下文.sessionProjections.状态(智能体.session,'turnBoundary')
            if 边界 is None or 边界['openTurnStartSeq'] is None:
                raise 呈现错误('present 需要在一个打开的轮次内调用')

            #张数越界或没有工作区就拒绝
            if len(文件列表)==0 or len(文件列表)>最大文件:
                raise 呈现错误(f'present 接受 1 到 {最大文件} 个文件')
            工作目录=上下文.workingDirectory.确保目录(智能体)
            if 工作目录 is None:
                raise 呈现错误('present 需要一个工作区')
            选项=解析选项(工作目录)

            #先看链接本身，再解析后确认是普通文件
            文件表=[]
            for 文件 in 文件列表:
                路径=文件['path']
                if len(路径.strip())==0:
                    raise 呈现错误('present 需要非空的文件路径')
                条目=上下文.fs.链接状态(路径,解析选项(工作目录))#不跟随末段链接
                if 条目 is not None and 条目.类型!='file':
                    raise 呈现错误(f'无法呈现 {路径}: 不是普通文件')
                目标=上下文.fs.解析(路径,选项)
                信息=上下文.fs.状态(目标)
                if 信息 is None:
                    raise 路径不存在(
                        f'无法呈现 {路径}: 文件不存在。请核对路径，必要时先创建文件再重试。')
                if 信息.类型!='file':
                    raise 呈现错误(f'无法呈现 {路径}: 不是普通文件')
                文件表.append(呈现文件(上下文.fs.进程路径(目标),文件['description'] if 'description' in 文件 else None))

            #调用还没结束，先按调用号放下声明
            文件字典=[一项.转字典() for 一项 in 文件表]
            待定[执行.调用号]={'session':智能体.session,'turn':边界['lastTurn'],'files':文件字典}
            return 呈现结果(边界['lastTurn'],tuple(文件表))

        def 工具结果(派发对象:object,执行上下文:工具执行,结果:dict):
            '成功的最终结果才追加 deliverables/presented'
            交付=待定.pop(执行上下文.调用号,None)
            if 交付 is None or 结果['isError']:
                return
            交付['session'].追加('deliverables/presented',{
                'turn':交付['turn'],
                'callId':执行上下文.调用号,
                'files':交付['files'],
            })
        上下文.监听('tools/result',工具结果)
        return 呈现


default=呈现工具插件
