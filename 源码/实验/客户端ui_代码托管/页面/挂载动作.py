'提示、复制、创建变更请求、评审引用和恢复'
from __future__ import annotations
lazy import os
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..宿主.面板控制器 import 工作树已开始
lazy from .挂载公共 import 获取会话,包装调用,读取远程失败
lazy from ..评审.评审 import 格式化评审评论
lazy from ..差异视图.变更地址 import 读取编号
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ..会话与工作树.来源 import 提示来源

__all__=[]


def 创建动作(上下文:上下文,会话存储:可调用,提示:提示来源)->tuple:
    '提示和远程调用的一组动作'
    def 确认落定(结果:object,失败键:str)->bool:
        '成功则 True。会话已开始时换一条提示'
        if callable(结果):
            try:
                结果=结果()
            except (工作树已开始,RuntimeError,OSError,ValueError,TypeError) as 错误:
                if isinstance(错误,工作树已开始):
                    提示.报告('toast.worktreeStarted')
                else:
                    提示.报告(失败键)
                return False
        异常=结果.get('异常') if isinstance(结果,dict) else None
        if isinstance(异常,工作树已开始):
            提示.报告('toast.worktreeStarted')
            return False
        if 读取远程失败(结果) is None and not (isinstance(结果,dict) and 结果.get('ok') is False):
            if isinstance(结果,dict) and 结果.get('ok') is True:
                return True
            if not isinstance(结果,dict) or 'ok' not in 结果:
                return True
        提示.报告(失败键)
        return False

    def 复制文本(窗口:object,文本:str,成功提示键:str):
        '写进剪贴板。失败另给提示'

        def 成功():
            '复制成功'
            提示.报告(成功提示键,{'tone':'success'})

        def 失败():
            '复制失败'
            提示.报告('toast.copyFailed')

        try:
            窗口.navigator.clipboard.writeText(文本)#同步写入
            成功()
        except Exception:
            失败()

    def 创建变更请求(会话标识:str):
        '用当前语言向会话发送一条用户消息'
        文本='为本会话的变更创建变更请求'
        范围=上下文.sessions.scope(会话标识)
        对话=None if 范围 is None else 范围.get('conversation')
        if 对话 is None:
            提示.报告('toast.promptFailed')
            return

        def 成功():
            '已经发出'
            提示.报告('toast.prompted',{'tone':'success','params':{'text':文本}})

        def 失败():
            '没发出去'
            提示.报告('toast.promptFailed')

        try:
            对话.send(文本)#失败则抛出
            成功()
        except Exception:
            失败()

    def 加入输入(会话标识:str,选择:dict)->bool:
        '把评论当作引用放进主输入框，编号接着已有的评论'
        对话=上下文.get('conversation')
        if 对话 is None:
            return False
        绑定=上下文.sessions.binding(会话标识)
        if 绑定 is None:
            return False
        输入=对话.input.shellFor(绑定)
        草稿=输入.读输入().get('draft') or ''
        编号=[]
        import re
        for 匹配 in re.finditer(r'(?:^|\n)(?:> )?## User Comment (\d+)',草稿):
            编号.append(int(匹配.group(1)))
        下一=1 if len(编号)==0 else max(编号)+1
        return 输入.insertQuote(格式化评审评论(选择,下一))

    def 读取变更称呼(条目:dict)->str:
        '提示里怎么称呼这个变更请求'
        编号=读取编号(条目)
        if 编号 is None:
            快照=条目.get('snapshot')
            if isinstance(快照,dict) and 快照.get('title'):
                return 快照['title']
            return 条目.get('url') or ''
        return '#'+str(编号)

    def 移除(会话标识:str,条目:dict):
        '从本会话移除，并在认得出网址时提供撤销'
        def 完成(结果:object):
            '移除成功才提示撤销'
            if not 确认落定(结果,'toast.removeFailed'):
                return
            选项={'tone':'success','params':{'name':读取变更称呼(条目)}}
            if 条目.get('ref') is not None:
                def 撤销():
                    '重新跟踪'
                    def 恢复结果(恢复:object):
                        '撤销失败另给提示'
                        确认落定(恢复,'toast.undoFailed')
                    恢复结果(包装调用(lambda:上下文.forgePanel.跟踪(获取会话(上下文,会话标识),条目['url'],None)))
                选项['undo']=撤销
            提示.报告('toast.removed',选项)
        完成(包装调用(lambda:上下文.forgePanel.撤下(获取会话(上下文,会话标识),条目['url'],None)))

    def 读取宿主快照()->dict:
        '本机家目录。页面用来缩短检出路径'
        return {'home':os.path.expanduser('~'),'isLoopback':True}

    宿主=读取宿主快照()

    def 恢复(会话标识:str)->str|None:
        '恢复工作树。失败把说明交回去'
        结果=包装调用(lambda:上下文.forgePanel.恢复工作树(获取会话(上下文,会话标识),None))
        失败=读取远程失败(结果)
        if 失败 is not None:
            return 失败['message']
        提示.报告('toast.restored',{'tone':'success'})
        return None

    return 确认落定,复制文本,创建变更请求,加入输入,读取变更称呼,移除,宿主,恢复
