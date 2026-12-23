'在原生观察和输入之前核对应用程序同意'
from __future__ import annotations
import threading
from collections.abc import Callable as 可调用
from dataclasses import dataclass as 数据类
from typing import TYPE_CHECKING as 仅类型检查
from ...交互.用户提问 import 用户取消提问,委托调用方不可提问,提问请求 as 用户提问请求
from .原生客户端 import 原生错误
from .应用程序类型 import 应用程序许可,应用程序授权,访问选项
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .原生客户端 import 原生客户端

__all__=['应用程序访问']

@数据类(frozen=True)
class 客户端选择:
    '一个原生客户端上已同意的句柄'
    智能体:object
    句柄:dict

@数据类(frozen=True)
class 选择记录:
    '一个句柄上记下的身份和范围'
    身份:object
    范围:str

@数据类(frozen=True)
class 活动操作:
    '一次还没结束的同意或原生操作'
    智能体:object
    客户端:object
    身份:object
    完成:object

class 应用程序访问:
    '拥有应用程序同意。保存的访问去掉后，新的操作不再放行'

    def __init__(自身,上下文:上下文,选项:访问选项):
        '监听易失配置，并在本纤程拆除时取消同意等待'
        自身._上下文=上下文
        自身._选项=选项#grants 与可选 save
        自身._客户端={}
        自身._拒绝={}
        自身._活动=[]
        自身._选择锁=threading.Lock()
        自身._选择中={}#同一智能体同一身份串行
        自身._变更锁=threading.Lock()#保存串行
        自身._释放锁=threading.Lock()#释放只做一次
        自身._已释放=False
        def 易失更新(*位置参数:object):
            '保存的许可变了就核对仍在使用的选择'
            自身._调和()
        上下文.监听('loader/volatile-update',易失更新)
        def 挂拆除()->可调用:
            '纤程拆除时释放'
            def 拆除():
                '取消同意等待并等操作结束'
                自身.释放()
            return 拆除
        上下文.副作用(挂拆除,'cua-application-access.dispose')#随纤程

    def 释放(自身):
        '取消同意等待，并等到拥有的操作结束'
        with 自身._释放锁:
            if 自身._已释放:
                开始=False
            else:
                自身._已释放=True
                开始=True
        if not 开始:
            return
        自身._变更锁.acquire()#等当前保存结束
        自身._变更锁.release()#不占着锁
        for 操作 in list(自身._活动):
            操作.完成.wait()
        自身._客户端.clear()
        自身._拒绝.clear()

    def 选择(自身,智能体:object,客户端:原生客户端,句柄:str,身份:应用程序授权,信号:object):
        '为新选出的原生句柄取得同意。自由文本不能授权'
        def 做():
            '在这次操作的寿命里完成选择'
            def 体内(寿命:object):
                '核对已有选择，否则向人提问'
                # 已有选择仍被允许时不再问人
                现有=自身._客户端.get(客户端)
                选中记录=None if 现有 is None else 现有.句柄.get(句柄)
                if not 客户端.已释放 and 选中记录 is not None and 自身._允许(选中记录):
                    return
                已保存=身份.可持久化 and any(许可项.标识==身份.标识 for 许可项 in 自身._选项.授予())
                范围='persistent'#缺省长期
                拒绝表=自身._拒绝.get(id(智能体))
                # 这个任务已经拒绝，或辅助进程已关，就直接失败；否则等人回答
                if not 已保存 and 拒绝表 is not None and 身份.标识 in 拒绝表:
                    raise 自身._拒绝错误(身份)
                if 客户端.已释放:
                    raise 原生错误('辅助进程已关闭；请重新获取应用程序句柄')
                if not 已保存:
                    范围=自身._询问(智能体,身份,寿命)
                if 客户端.已释放:
                    raise 原生错误('辅助进程已关闭；请重新获取应用程序句柄')
                # 同意之后记下句柄；同一任务换客户端时，已发出的操作继续
                状态=自身._客户端.get(客户端)
                if 状态 is None:
                    状态=客户端选择(智能体,{})
                for 先前,先前状态 in list(自身._客户端.items()):
                    if 先前状态.智能体 is 智能体 and 先前 is not 客户端:
                        del 自身._客户端[先前]
                状态.句柄[句柄]=选择记录(身份,范围)
                自身._客户端[客户端]=状态
                if 拒绝表 is not None:
                    拒绝表.pop(身份.标识,None)
            自身._在操作中(智能体,客户端,身份,信号,体内)
        自身._按序(智能体,身份.标识,做)

    def 运行(自身,客户端:原生客户端,句柄:str,信号:object,派发:可调用)->object:
        '在真正发出原生工作时核对仍然有效的同意'
        状态=自身._客户端.get(客户端)
        选中记录=None if 状态 is None else 状态.句柄.get(句柄)
        if 状态 is None or 选中记录 is None:
            raise 原生错误('读取或控制之前，请先用 getApp 选择应用程序并取得用户同意')
        if not 自身._允许(选中记录):
            自身._作废(选中记录.身份.标识,状态.智能体)#不打断已经发出的操作
            raise 原生错误('应用程序访问已被撤销；请停止使用此应用程序')
        if 客户端.已释放:
            raise 原生错误('辅助进程已关闭；请重新获取应用程序句柄')
        return 自身._在操作中(状态.智能体,客户端,选中记录.身份,None,派发)

    def 忘记(自身,智能体:object):
        '丢掉已拆除任务的临时决定和同意过的句柄'
        for 客户端,状态 in list(自身._客户端.items()):
            if 状态.智能体 is 智能体:
                del 自身._客户端[客户端]
        自身._拒绝.pop(id(智能体),None)

    def _按序(自身,智能体:object,标识:str,选择:可调用):
        '同一个任务对同一个应用程序的选择排成一队'
        with 自身._选择锁:
            选择锁表=自身._选择中.get(id(智能体))
            if 选择锁表 is None:
                选择锁表={}
                自身._选择中[id(智能体)]=选择锁表
            锁=选择锁表.get(标识)
            if 锁 is None:
                锁=threading.Lock()
                选择锁表[标识]=锁
        with 锁:#失败也占用到结束
            选择()

    def _在操作中(自身,智能体:object,客户端:原生客户端,身份:应用程序授权,信号:object,派发:可调用)->object:
        '登记活动操作'
        操作=活动操作(智能体,客户端,身份,threading.Event())
        自身._活动.append(操作)
        try:
            return 派发(None)
        finally:
            if 操作 in 自身._活动:
                自身._活动.remove(操作)
            操作.完成.set()

    def _询问(自身,智能体:object,身份:应用程序授权,信号:object)->str:
        '向人要同意。返回 task 或 persistent'
        # 没有提问服务就失败；能写入且身份可持久化时才给出始终允许
        提问=自身._上下文.获取服务('userQuestions',False)
        if 提问 is None:
            raise 原生错误('没有可以回答应用程序访问请求的人')
        选项=[{'label':'仅本次任务允许'},{'label':'拒绝'}]
        保存=自身._写入器()
        if 身份.可持久化 and 保存 is not None:
            选项.append({'label':'始终允许'})
        问题='是否允许计算机操作在需要时启动、读取、截取并控制 '+身份.名称+'？'
        细节='应用程序：'+身份.可执行路径+'\n任务访问适用于所选应用程序实例，包括必要时启动它。macOS 权限和对敏感操作的批准仍然分开。已保存的访问可以从本提供方配置中删除对应的 allowedApps 条目来撤销。任务访问随任务结束。'
        # 等人回答；取消记成拒绝，委托调用不能在这里批
        try:
            结果=提问.提问(用户提问请求.从原始(提问请求(智能体,信号,问题,细节,选项)))
        except 用户取消提问:
            自身._作废(身份.标识,智能体)
            raise 自身._拒绝错误(身份)
        except 委托调用方不可提问:
            raise 原生错误('委托任务里无法批准应用程序访问；请让主任务执行此操作')
        # 自由文本或不是唯一选项都不算同意；始终允许才写入
        答案=None
        for 答案项 in 结果.answers if hasattr(结果,'answers') else 结果['answers']:
            if 答案项['id']=='cua-app-access':
                答案=答案项
                break
        自定义=''
        选中标签=[]
        if 答案 is not None:
            自定义=答案['custom'] if 'custom' in 答案 and 答案['custom'] is not None else ''
            选中标签=答案['selected'] if 'selected' in 答案 and 答案['selected'] is not None else []
        选中=选中标签[0] if 自定义.strip()=='' and len(选中标签)==1 else None
        if 选中=='仅本次任务允许':
            return 'task'
        if 选中=='始终允许' and 身份.可持久化 and 保存 is not None:
            授予=身份.转许可()#不写 persistable
            def 更新(现有:list)->list:
                '换掉同一身份的旧记录'
                return [旧许可 for 旧许可 in 现有 if 旧许可.标识!=身份.标识]+[授予]
            自身._持久化(更新)
            return 'persistent'
        自身._作废(身份.标识,智能体)
        raise 自身._拒绝错误(身份)

    def _允许(自身,选择:选择记录)->bool:
        '任务范围保持允许；长期范围还要仍在保存的许可里'
        if 选择.范围=='task':
            return True
        return any(许可项.标识==选择.身份.标识 for 许可项 in 自身._选项.授予())

    def _拒绝错误(自身,身份:应用程序授权)->原生错误:
        '人拒绝之后不能重试，也不能换工具绕过'
        return 原生错误('用户拒绝了对 '+身份.名称+' 的访问。不要重试，也不要使用其他工具绕过这一决定。')

    def _记下拒绝(自身,智能体:object,身份:应用程序授权):
        '这个任务对这个身份的拒绝留到任务结束'
        拒绝记录=自身._拒绝.get(id(智能体))
        if 拒绝记录 is None:
            拒绝记录={}
            自身._拒绝[id(智能体)]=拒绝记录
        拒绝记录[身份.标识]=身份.转许可()#只留展示字段

    def _作废(自身,标识:str,智能体:object=None):
        '这个身份不再用于新的选择。已经发出的原生操作继续跑完'
        for 客户端,状态 in list(自身._客户端.items()):
            句柄表=状态.句柄
            for 句柄,选择项 in list(句柄表.items()):
                if 选择项.身份.标识!=标识:
                    continue
                if 智能体 is not None and 状态.智能体 is not 智能体:
                    continue
                自身._记下拒绝(状态.智能体,选择项.身份)
                del 句柄表[句柄]
            if len(句柄表)==0 and 自身._客户端.get(客户端) is 状态:
                del 自身._客户端[客户端]
        for 操作 in list(自身._活动):
            if 操作.身份.标识!=标识:
                continue
            if 智能体 is not None and 操作.智能体 is not 智能体:
                continue
            自身._记下拒绝(操作.智能体,操作.身份)

    def _调和(自身):
        '长期许可从配置里消失时取消仍在使用的选择'
        for 状态 in list(自身._客户端.values()):
            for 选择项 in list(状态.句柄.values()):
                if not 自身._允许(选择项):
                    自身._作废(选择项.身份.标识)

    def _写入器(自身)->可调用|None:
        'save 是零参数函数，返回当前的写入器或空'
        if 自身._选项.保存 is None:
            return None
        return 自身._选项.保存()

    def _持久化(自身,更新:可调用):
        '串行保存。没有写入器就失败'
        with 自身._变更锁:
            保存=自身._写入器()
            if 保存 is None:
                raise RuntimeError('此组合无法保存应用程序权限')
            保存(更新(自身._选项.授予()))

def 提问请求(智能体:object,信号:object,问题:str,细节:str,选项:list)->dict:
    '组装用户提问服务要的请求'
    return {'questions':[{
        'id':'cua-app-access',#稳定题号
        'question':问题,
        'detail':细节,
        'options':选项,
    }],'agent':智能体,'signal':信号}
