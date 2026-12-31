'按会话保留输入壳'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import weakref#按绑定身份弱引用
lazy from ..异常 import 对话错误
lazy from .外壳 import 会话输入壳
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ..草稿 import 草稿

__all__=['输入枢纽']

class 输入枢纽:
    '每个仍在的会话绑定一份壳'
    def __init__(自身,上下文:上下文):
        '空表'
        自身.上下文=上下文
        自身.壳表=weakref.WeakKeyDictionary()#绑定对象到壳。键就是绑定本身，按身份比较，不靠会复用的 id；作用域拆除时显式删

    def shellFor(自身,绑定:object,初始草稿:草稿|None=None)->会话输入壳:
        '按绑定取壳。壳第一次建出来时把存储里的草稿放进去'
        已有=自身.壳表.get(绑定)
        if 已有 is not None:
            return 已有
        会话=绑定.session
        def 读触发()->object|None:
            '当前作用域上的输入触发器'
            服务=绑定.ctx.get('inputTriggers') if hasattr(绑定.ctx,'get') else None
            if 服务 is None:
                return None
            if hasattr(服务,'sessionOf'):
                return 服务.sessionOf(绑定.ctx)
            return 服务
        def 读弹层()->object|None:
            '当前作用域上可关掉的弹层'
            服务=绑定.ctx.get('commandUi') if hasattr(绑定.ctx,'get') else None
            if 服务 is None:
                return None
            if hasattr(服务,'popupFor'):
                return 服务.popupFor(绑定.ctx)
            return 服务
        def 发送(文本:str,附件:list,方式:str)->dict:
            '交给会话服务做一次带附件的发送'
            控制器=自身.上下文.conversation#conversation 已在依赖里声明
            return 控制器.sendSession(会话,文本,附件,方式)
        壳=会话输入壳(自身.上下文,会话,读触发,读弹层,发送)
        if 初始草稿 is not None:
            壳.setDraft(初始草稿)
        自身.壳表[绑定]=壳
        def 拆():
            '作用域结束时放掉壳'
            def 摘():
                '中止并忘掉'
                if 自身.壳表.get(绑定) is 壳:
                    壳.释放()
                    del 自身.壳表[绑定]
            return 摘
        if hasattr(绑定.ctx,'effect'):
            绑定.ctx.effect(拆,'ui-conversation: input shell')
        return 壳

    def shell(自身,会话标识:str,初始草稿:草稿|None=None)->会话输入壳:
        '按会话标识取壳。绑定必须还在'
        绑定=自身.上下文.sessions.binding(会话标识)
        if 绑定 is None:
            raise 对话错误('ui-conversation: session "'+str(会话标识)+'" resolved no binding')
        return 自身.shellFor(绑定,初始草稿)

    def canPickFiles(自身,会话标识:str)->bool:
        '壳不在裁决或提交中就可以选文件'
        try:
            壳=自身.shell(会话标识)
        except Exception:
            return False
        return 壳.snapshot.阶段 not in ('adjudicating','submitting')

    def pickFiles(自身,会话标识:str):
        '让编辑器打开文件选择'
        壳=自身.shell(会话标识)
        if 壳.editor is not None and hasattr(壳.editor,'pickFiles'):
            壳.editor.pickFiles()

    def inputTriggers(自身,会话标识:str)->object|None:
        '这份会话的输入触发器'
        绑定=自身.上下文.sessions.binding(会话标识)
        if 绑定 is None:
            return None
        壳=自身.shellFor(绑定)
        return 壳.读触发()

    def 供(自身,作用域:object)->会话输入壳:
        '队列停靠按作用域找到壳，用来发通知'
        标识=None
        if hasattr(作用域,'sessionId'):
            标识=作用域.sessionId
        elif hasattr(作用域,'get'):
            标识=作用域.get('sessionId')
        return 自身.shell(标识)
