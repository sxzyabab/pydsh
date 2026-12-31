'原生 v4 分叉结果身份与未启动错误校验'
from __future__ import annotations
lazy from ..异常 import 会话格式错误
lazy from ..json import 十进制序号模式,会话格式json工具

__all__=['分叉结果工具']

class 分叉结果工具:
    '围绕原生 v4 分叉结果身份与未启动错误校验的操作'

    @staticmethod
    def 断言v4分叉结果(行:object):
        '校验分叉生成的未启动结果，不改其身份或文本'
        #不是未启动的分叉工具结果就返回
        if not 会话格式json工具.是否会话格式json对象(行) or 行.get('type')!='tool/result':
            return
        数据=行.get('data')
        if not 会话格式json工具.是否会话格式json对象(数据):
            return
        错误=数据.get('error')
        消息=数据.get('message')
        if (not 会话格式json工具.是否会话格式json对象(错误) or 错误.get('code')!='TOOL_NOT_STARTED'
            or not 会话格式json工具.是否会话格式json对象(消息) or not isinstance(消息.get('id'),str)
            or not 消息['id'].startswith('forked-tool-result-')):
            return

        #从 id 后缀和表面操作取出序号与文本块
        来源=消息.get('source')
        调用标识=来源.get('callId') if 会话格式json工具.是否会话格式json对象(来源) else None
        前缀=f'forked-tool-result-{调用标识}-'
        后缀=消息['id'][len(前缀):]
        操作=行.get('surfaceOp')
        替换=会话格式json工具.是否会话格式json对象(操作) and 操作.get('op')=='replace'
        匹配=十进制序号模式.fullmatch(后缀)
        序号=int(后缀) if 匹配 is not None else None
        内容=消息.get('content')
        文本=内容[0] if isinstance(内容,list) and len(内容)==1 else None
        溯源=行.get('sourceEventSeqs') if 'sourceEventSeqs' in 行 else None

        #身份、序号、替换切口和文本块必须同时合法
        if (not isinstance(调用标识,str) or not 消息['id'].startswith(前缀)
            or 匹配 is None or 序号 is None
            or (替换 and (not isinstance(行.get('seq'),(int,float)) or isinstance(行.get('seq'),bool) or 序号>=行['seq']))
            or ((not 替换) and 序号!=行.get('seq'))
            or 错误.get('name')!='ToolNotStartedError'
            or ((not 替换) and (溯源 is not None or 操作!='append'))
            or (替换 and (not isinstance(溯源,list) or len(溯源)!=1 or 溯源[0]!=序号))
            or 消息.get('role')!='tool' or 消息.get('isError') is not True or 消息.get('toolCallId')!=调用标识
            or not 会话格式json工具.是否会话格式json对象(来源) or 来源.get('kind')!='tool'
            or not 会话格式json工具.是否会话格式json对象(文本) or 文本.get('type')!='text' or not isinstance(文本.get('text'),str)):
            raise 会话格式错误('非法的 V4 未启动分叉结果')
