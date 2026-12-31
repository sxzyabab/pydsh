'`turnOutline` 投影单元。草稿是尚未结束的这一轮回复预览；轮次条目里的 prompt 和 response 是截断后的导航文本'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类,replace as 替换
lazy from ...基础设施.通用工具 import utf8字节数
lazy from ..会话投影 import 投影定义
if 仅类型检查:
    from ...内核.会话 import 会话事件

提示预览上限=50#导航卡片一行预算
回复预览上限=120#导航卡片至多三行预算
__all__=['轮次大纲投影定义','提示预览上限','回复预览上限']#仅中文公开名

@数据类(frozen=True)
class 轮次条目:
    '导航里的一轮：轮次号、起始序号、提示预览与回复预览'
    轮次:int
    序号:int
    提示:str
    回复:str

    @classmethod
    def 从原始(类,记录:dict)->轮次条目:
        '从检查点字典收成一条轮次'
        return 类(记录['turn'],记录['seq'],记录['prompt'],记录['response'])

    def 转字典(自身)->dict:
        '写成检查点字典'
        return {'turn':自身.轮次,'seq':自身.序号,'prompt':自身.提示,'response':自身.回复}


@数据类(frozen=True)
class 轮次大纲状态:
    '已提交的轮次列表，加上尚未结束的这一轮草稿'
    轮次:tuple
    草稿:str

    @classmethod
    def 从原始(类,记录:dict)->轮次大纲状态:
        '从注册表交来的检查点字典收成折叠状态'
        条目=[]
        列表=记录['turns'] if 'turns' in 记录 else []
        for 一项 in 列表:
            条目.append(轮次条目.从原始(一项))
        草稿=记录['draft'] if 'draft' in 记录 else ''
        return 类(tuple(条目),草稿)

    def 转字典(自身)->dict:
        '写成检查点字典'
        列表=[]
        for 一项 in 自身.轮次:
            列表.append(一项.转字典())
        return {'turns':列表,'draft':自身.草稿}


class 轮次大纲工具:
    '围绕轮次大纲导航预览文本的操作'

    @staticmethod
    def 生成预览(内容:list|None,上限:int)->str:
        '空格拼接文本块、折叠空白，超出上限时以省略号结尾'
        文本=''
        未读完=False
        if 内容 is None:
            return ''
        for 内容块 in 内容:
            类型=内容块['type']
            if 类型!='text':
                continue
            if utf8字节数(文本)>=上限*2:
                未读完=True
                break
            原文=内容块['text'] if 'text' in 内容块 else ''
            裁剪=len(原文)>上限*2
            片段=原文[:上限*2] if 裁剪 else 原文
            文本=片段 if 文本=='' else 文本+' '+片段
            if 裁剪:
                未读完=True
                break
        归一=' '.join(文本.split())
        if len(归一)>上限-1:
            return 归一[:上限-1].rstrip()+'…'
        return 归一+'…' if 未读完 else 归一

def 生成轮次大纲初值(会话头:dict|None=None)->dict:
    '折叠初始状态。会话头不参与初值'
    return 轮次大纲状态((),'').转字典()

def 应用轮次大纲(状态:dict,事件:会话事件)->dict:
    '纯折叠 turnOutline。检查点字典只在注册表边界进出'
    当前=轮次大纲状态.从原始(状态)
    类型=事件.类型
    数据=事件.数据
    序号=事件.序号
    轮次列表=list(当前.轮次)
    草稿=当前.草稿

    #开轮时追加一条空导航；序号不前进就保持原状态
    if 类型=='turn/start':
        末条=轮次列表[-1] if len(轮次列表)>0 else None
        轮次号=数据['turn'] if 'turn' in 数据 else None
        if 末条 is not None and 轮次号 is not None and 轮次号<=末条.轮次:
            return 状态
        轮次列表.append(轮次条目(轮次号,序号,'',''))
        return 轮次大纲状态(tuple(轮次列表),'').转字典()

    #第一条用户消息写入提示预览，已有预览则不动
    if 类型=='user/message':
        来源=数据['source'] if 'source' in 数据 else {}
        if 来源['kind']!='user':
            return 状态
        末条=轮次列表[-1] if len(轮次列表)>0 else None
        if 末条 is None or 末条.提示!='':
            return 状态
        提示=轮次大纲工具.生成预览(数据['content'] if 'content' in 数据 else None,提示预览上限)
        if 提示=='':
            return 状态
        轮次列表[-1]=替换(末条,提示=提示)
        return 轮次大纲状态(tuple(轮次列表),草稿).转字典()

    #助手消息只改开放轮次的草稿
    if 类型=='assistant/message':
        消息=数据['message'] if 'message' in 数据 else {}
        新草稿=轮次大纲工具.生成预览(消息['content'] if 'content' in 消息 else None,回复预览上限)
        if 新草稿=='' or 新草稿==草稿:
            return 状态
        return 轮次大纲状态(tuple(轮次列表),新草稿).转字典()

    #轮次结束时把草稿提交进条目，然后清掉草稿
    if 类型=='turn/end':
        if 草稿=='':
            return 状态
        末条=轮次列表[-1] if len(轮次列表)>0 else None
        if 末条 is None or 末条.回复==草稿:
            return 轮次大纲状态(tuple(轮次列表),'').转字典()
        轮次列表[-1]=替换(末条,回复=草稿)
        return 轮次大纲状态(tuple(轮次列表),'').转字典()
    return 状态

def 生成轮次大纲视图(状态:dict)->list:
    'wire 视图投影 turns 数组'
    当前=轮次大纲状态.从原始(状态)
    列表=[]
    for 一项 in 当前.轮次:
        列表.append(一项.转字典())
    return 列表

轮次大纲投影定义=投影定义(
    'turnOutline',2,None,生成轮次大纲初值,应用轮次大纲,生成轮次大纲视图,
)
