'把导出里的搜索、打开与文件片段变成会话事件里的工具调用和结果'
from __future__ import annotations
lazy import hashlib,json
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...web.工具_web import (
    搜索输出工具,
    抓取输出工具,
)
if 仅类型检查:
    from .格式 import 导出文件,搜索片段,打开片段
__all__=['待写入调用','工具片段工具','合成文件前缀','抓取输出字符']

合成文件前缀='deepseek-chat-export:'
抓取输出字符=4000#导入的页面正文只是一句说明，沿用 web_fetch 格式化的字符上限


@数据类(frozen=True)
class 待写入调用:
    '一次要写进种子的工具调用和它的结果。呈现元为 None 时工具结果不带 meta'
    调用块:dict
    结果块:tuple
    是错误:bool
    呈现元:dict|None=None


class 工具片段工具:
    '导出片段到会话工具调用、结果与文件引用的转换'

    @staticmethod
    def 构造合成文件引用(文件:导出文件)->dict:
        '导出里没有字节的文件。标识由导出文件标识决定，同一份导出再导入还是这个引用'
        叶子名=文件.文件名[max(文件.文件名.rfind('/'),文件.文件名.rfind('\\'))+1:]
        干净字符=[]
        for 字符 in 叶子名:
            #控制字符进不了显示名，导出里的原名可能夹着它们
            字符码=ord(字符)
            if 字符码<32 or 字符码==127:
                continue
            干净字符.append(字符)
        文本=''.join(干净字符).strip()
        显示名='file' if len(文本)==0 else 文本
        摘要=hashlib.sha256((合成文件前缀+文件.标识).encode('utf-8')).hexdigest()
        return {'attachmentId':'sha256:'+摘要,'name':显示名,'bytes':文件.字节数}

    @staticmethod
    def 读取非空文本(文本值:str|None)->str|None:
        '空白字符串当成没有'
        if 文本值 is None:
            return None
        if len(文本值.strip())==0:
            return None
        return 文本值

    @staticmethod
    def 构造搜索调用(标识:str,片段:搜索片段)->待写入调用|None:
        '失败的搜索记成错误。没有查询的未失败搜索不回放'
        查询=[]
        for 查询项 in 片段.查询:
            if len(查询项.strip())>0:
                查询.append(查询项)
        调用块={
            'type':'tool-call',
            'id':标识,
            'name':'web_search',
            'arguments':json.dumps({'queries':查询},ensure_ascii=False,separators=(',',':')),
        }
        if 片段.状态=='FAILED':
            return 待写入调用(
                调用块,
                ({'type':'text','text':'错误：导出把这次搜索记成失败。'},),
                True,
            )
        if len(查询)==0:
            return None
        #来源按 web_search 的字段名收，缺的字段不写进去
        来源=[]
        for 结果项 in 片段.结果:
            一条={'url':结果项.网址}
            标题=工具片段工具.读取非空文本(结果项.标题)
            摘要=工具片段工具.读取非空文本(结果项.摘要)
            发布=工具片段工具.读取非空文本(结果项.发布于)
            if 标题 is not None:
                一条['title']=标题
            if 摘要 is not None:
                一条['snippet']=摘要
            if 发布 is not None:
                一条['publishedAt']=发布
            来源.append(一条)
        搜索值={'sources':来源,'truncated':False}
        return 待写入调用(
            调用块,
            ({'type':'text','text':搜索输出工具.格式化搜索输出(搜索值)},),
            False,
            搜索输出工具.搜索元自值(搜索值),
        )

    @staticmethod
    def 构造打开调用(标识:str,片段:打开片段,网址:str)->待写入调用:
        '打开成功时正文只有标题和一句导出里没有页面内容的说明'
        调用块={
            'type':'tool-call',
            'id':标识,
            'name':'web_fetch',
            'arguments':json.dumps({'url':网址},ensure_ascii=False,separators=(',',':')),
        }
        if 片段.状态!='FINISHED':
            return 待写入调用(
                调用块,
                ({'type':'text','text':'错误：无法打开该页面。'},),
                True,
            )
        标题=工具片段工具.读取非空文本(片段.标题)
        说明='DeepSeek 聊天导出里没有包含页面内容。'
        正文=说明 if 标题 is None else 标题+'\n\n'+说明
        抓取值={'url':网址,'statusCode':200,'truncated':False,'body':{'kind':'text','content':正文}}
        return 待写入调用(
            调用块,
            ({'type':'text','text':抓取输出工具.格式化抓取输出(抓取值,抓取输出字符)},),
            False,
            抓取输出工具.抓取元自值(抓取值,抓取输出字符),
        )

    @staticmethod
    def 构造工具结果(标识:str,调用:待写入调用)->dict:
        '把待写入调用收成 tool/result 消息；工具来源与 toolCallId 必须同为调用标识'
        调用标识=调用.调用块['id']
        return {
            'id':标识,
            'role':'tool',
            'content':list(调用.结果块),
            'isError':调用.是错误,
            'source':{'kind':'tool','callId':调用标识},
            'toolCallId':调用标识,
        }
