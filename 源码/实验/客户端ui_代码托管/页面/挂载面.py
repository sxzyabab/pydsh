'变更请求页签、变更视图、进度卡片和工作树选项的动作面'
from __future__ import annotations
lazy import threading
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .挂载公共 import 获取会话,包装调用,读取远程值,打开链接
lazy from ..评审.评审队列 import 评审队列
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ..会话与工作树.来源 import 提示来源

__all__=[]


def 创建面(上下文:上下文,会话存储:可调用,提示:提示来源,翻译:object,确认落定:可调用,复制文本:可调用,创建变更请求:可调用,加入输入:可调用,读取变更称呼:可调用,移除:可调用,恢复:可调用,宿主:dict)->tuple:
    '槽位注入要的四个动作面'
    def 页签面(会话标识:str,*位置参数:object)->dict:
        '变更请求标签页要的动作'
        存储项=会话存储(会话标识)
        def 刷新()->bool:
            '重读变更请求面板'
            def 执行刷新():
                '真正重读一次'
                return 上下文.forgePanel.刷新(获取会话(上下文,会话标识),None)
            return 确认落定(执行刷新,'toast.refreshFailed')
        def 移除条目(条目:dict):
            '移除这一条变更请求'
            return 移除(会话标识,条目)
        def 读检查(网址:str,头提交:str,信号:object)->object:
            '读取变更请求的检查'
            def 执行检查():
                '真正读一次检查'
                return 上下文.forgePanel.检查变更请求(获取会话(上下文,会话标识),网址,头提交,信号)
            return 包装调用(执行检查)
        def 标为可评审(条目:dict)->object:
            '把变更请求标成可评审'
            def 执行标记():
                '真正标一次'
                return 上下文.forgePanel.标为可评审(获取会话(上下文,会话标识),条目['url'],None)
            return 包装调用(执行标记)
        def 合并变更请求(条目:dict,请求:dict)->object:
            '合并这条变更请求'
            def 执行合并():
                '真正合并一次'
                return 上下文.forgePanel.合并变更(获取会话(上下文,会话标识),条目['url'],请求['method'],请求['headSha'],None)
            return 包装调用(执行合并)
        def 恢复会话()->str|None:
            '恢复这个会话'
            return 恢复(会话标识)
        def 复制窗口文本(窗口:object,文本:str):
            '复制文本并提示成功'
            return 复制文本(窗口,文本,'toast.copied')
        def 复制窗口路径(窗口:object,路径:str):
            '复制路径并提示成功'
            return 复制文本(窗口,路径,'toast.pathCopied')
        def 创建请求():
            '新建变更请求'
            return 创建变更请求(会话标识)
        return {
            '面板':存储项['panel'],
            '宿主':宿主,
            '重连':存储项['panel'].重连,
            'refresh':刷新,
            'remove':移除条目,
            'readChecks':读检查,
            'markReady':标为可评审,
            'merge':合并变更请求,
            'restore':恢复会话,
            'openLink':打开链接,
            'copyText':复制窗口文本,
            'copyPath':复制窗口路径,
            'reportVisible':存储项['visibility'].设,
            'createChangeRequest':创建请求,
            'notices':提示,
            'nameOf':读取变更称呼,
            't':翻译,
        }

    def 变更面(会话标识:str,*位置参数:object)->dict:
        '变更视图要的读取和评审'
        存储项=会话存储(会话标识)

        def 评审于(描述:dict)->评审队列:
            '按会话和页签留一份队列。页签结束就清掉'
            信号=描述['signal']
            身份=id(信号)
            队列=存储项['reviews'].get(身份)
            if 队列 is None:
                队列=评审队列('dsh.forge-review.tab.v1.'+str([会话标识,描述['id']]),描述['window'])
                存储项['reviews'][身份]=队列

                def 清掉():
                    '关页签时清草稿'
                    if not 队列.关闭():
                        提示.报告('review.saveFailed')
                    存储项['reviews'].pop(身份,None)

                if 信号 is not None and 信号.is_set():
                    清掉()
                elif 信号 is not None:
                    def 等待中止():
                        '信号中止后清掉'
                        while not 信号.is_set():
                            if 信号.wait(0.2):
                                break
                        清掉()
                    threading.Thread(target=等待中止, daemon=True).start()
            return 队列

        def 读本地差异(范围:dict,信号:object)->object:
            '读取本地范围的差异'
            def 执行读取():
                '真正读一次差异'
                return 上下文.forgePanel.读取范围差异(获取会话(上下文,会话标识),范围,信号)
            return 包装调用(执行读取)
        def 读本地文本(范围:dict,路径:str)->object:
            '读取本地范围里的一个文件'
            def 执行读取():
                '真正读一次文件'
                return 上下文.forgePanel.读取范围文本(获取会话(上下文,会话标识),范围,路径,None)
            return 包装调用(执行读取)
        def 读变更请求差异(网址:str,信号:object)->object:
            '读取变更请求的差异'
            def 执行读取():
                '真正读一次差异'
                return 上下文.forgePanel.读取变更差异(获取会话(上下文,会话标识),网址,信号)
            return 包装调用(执行读取)
        def 读变更请求文本(网址:str,提交:str,路径:str)->object:
            '读取变更请求里的一个文件'
            def 执行读取():
                '真正读一次文件'
                return 上下文.forgePanel.读取变更文件(获取会话(上下文,会话标识),网址,提交,路径,None)
            return 包装调用(执行读取)
        def 加入评审输入(选择:dict)->bool:
            '把评审选择加进输入'
            return 加入输入(会话标识,选择)
        def 提交评审请求(网址:str,请求:dict)->object:
            '提交一条评审'
            def 执行提交():
                '真正提交一次'
                return 上下文.forgePanel.提交评审(获取会话(上下文,会话标识),网址,请求,None)
            return 包装调用(执行提交)
        def 复制窗口路径(窗口:object,路径:str):
            '复制路径并提示成功'
            return 复制文本(窗口,路径,'toast.pathCopied')
        def 创建请求():
            '新建变更请求'
            return 创建变更请求(会话标识)
        def 汇报(文案键:str,参数:dict|None=None):
            '按语气发一条通知'
            return 提示.报告(文案键,{
                'tone':'success' if 文案键 in ('review.published','review.submitted') else 'failure',
                **({} if 参数 is None else {'params':参数}),
            })
        return {
            '面板':存储项['panel'],
            '重连':存储项['panel'].重连,
            'localDiff':读本地差异,
            'localText':读本地文本,
            'changeRequestDiff':读变更请求差异,
            'changeRequestText':读变更请求文本,
            'addReviewToInput':加入评审输入,
            'reviewQueue':评审于,
            'submitReview':提交评审请求,
            'openLink':打开链接,
            'copyPath':复制窗口路径,
            'createChangeRequest':创建请求,
            'report':汇报,
            't':翻译,
        }

    def 进度面(会话标识:str,*位置参数:object)->dict:
        '创建卡片和缺失卡片的动作'
        存储项=会话存储(会话标识)
        def 停止创建()->bool:
            '停止创建变更请求'
            def 执行停止():
                '真正停止一次'
                return 上下文.forgePanel.停止创建(获取会话(上下文,会话标识),None)
            return 确认落定(执行停止,'toast.worktreeFailed')
        def 重试工作树()->bool:
            '重试工作树'
            def 执行重试():
                '真正重试一次'
                return 上下文.forgePanel.重试工作树(获取会话(上下文,会话标识),None)
            return 确认落定(执行重试,'toast.worktreeFailed')
        def 取消工作树()->bool:
            '取消工作树'
            def 执行取消():
                '真正取消一次'
                return 上下文.forgePanel.取消工作树(获取会话(上下文,会话标识),None)
            return 确认落定(执行取消,'toast.worktreeFailed')
        def 恢复会话()->str|None:
            '恢复这个会话'
            return 恢复(会话标识)
        def 继续在项目()->bool:
            '在项目里继续'
            def 执行继续():
                '真正继续一次'
                return 上下文.forgePanel.在项目继续(获取会话(上下文,会话标识),None)
            return 确认落定(执行继续,'toast.leaveFailed')
        return {
            '面板':存储项['panel'],
            'stop':停止创建,
            'retry':重试工作树,
            'withdraw':取消工作树,
            'restore':恢复会话,
            'leave':继续在项目,
            't':翻译,
        }

    def 工作树面(会话标识:str,*位置参数:object)->dict:
        '新会话那一行的工作树选项'
        存储项=会话存储(会话标识)
        def 请求工作树(起点:str|None)->bool:
            '请求工作树'
            def 执行请求():
                '真正请求一次'
                return 上下文.forgePanel.请求工作树(获取会话(上下文,会话标识),起点,None)
            return 确认落定(执行请求,'toast.worktreeFailed')
        def 取消工作树()->bool:
            '取消工作树'
            def 执行取消():
                '真正取消一次'
                return 上下文.forgePanel.取消工作树(获取会话(上下文,会话标识),None)
            return 确认落定(执行取消,'toast.worktreeFailed')
        def 读分支列表()->object:
            '读取远程分支列表'
            def 执行读取():
                '真正读取一次'
                return 上下文.forgePanel.读取分支列表(获取会话(上下文,会话标识),None)
            return 读取远程值(包装调用(执行读取))
        return {
            '面板':存储项['panel'],
            'request':请求工作树,
            'cancel':取消工作树,
            'branches':读分支列表,
            't':翻译,
        }

    return 页签面,变更面,进度面,工作树面
