'界面终端模型。视图键和宿主终端身份彼此独立，直接调用本树的 terminalController'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from dataclasses import dataclass as 数据类,replace as 替换
from threading import Thread as 线程类#先建线程再启动，避免清理表还没记下它就结束
from ....依赖.cordis import 服务
from uuid import uuid4#新终端身份
from ....api.终端控制器 import 终端不可用,取终端控制器错误#终端域失败
from .模型 import 终端视图
from .命令解释器偏好 import 首选命令解释器,记住命令解释器,接上页面 as 接终端页
from .关闭请求 import 终端关闭请求
from .绑定 import 终端绑定
from .窗口保持 import 终端窗口保持
from . import (
    命令解释器偏好,
    关闭请求,
    绑定,
    模型,
    窗口保持,
)
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=[
    '绑定',
    '关闭请求',
    '命令解释器偏好',
    '模型',
    '窗口保持',
    '客户端终端',
    '本树终端调用',
    '装上终端视图',
]#不把这些类再转给界面包根


@数据类(frozen=True)
class 释放线程:
    '后台释放窗口保持的那条线程。建好之后才能从进行中摘掉'
    线程:object=None


class 本树终端调用:
    'terminalController 的直接调用。需要智能体的方法先经 sessionController 解析'
    def __init__(自身,上下文:上下文):
        '记下上下文'
        自身._上下文=上下文

    def _获取控制器(自身)->object:
        '获取终端控制器'
        return 自身._上下文.获取服务('terminalController')

    def _智能体(自身,会话标识:str)->object:
        '解析或恢复这一会话的智能体'
        解析=自身._上下文.获取服务('sessionController').解析智能体(会话标识)
        #解析成功时直接给对象，失败或包一层时才是 dict
        if type(解析) is dict and 'error' in 解析:
            raise 解析['error']
        if type(解析) is dict and 'agent' in 解析:
            return 解析['agent']
        return 解析

    def 读取环境(自身,会话标识:str,信号:object)->dict:
        '这一会话的终端尺寸和输入限额'
        return 自身._获取控制器().读环境(自身._智能体(会话标识),信号)

    def 列出命令解释器(自身,会话标识:str,信号:object)->list:
        '这一会话已经安装的命令解释器'
        return 自身._获取控制器().列出壳(自身._智能体(会话标识),信号)

    def 列出终端(自身,会话标识:str)->list:
        '这一会话还留着的终端'
        return 自身._获取控制器().列出终端(会话标识)

    def 创建终端(自身,会话标识:str,请求:dict,信号:object)->dict:
        '向宿主分配一路终端'
        return 自身._获取控制器().创建终端(自身._智能体(会话标识),请求,信号)

    def 修改标题(自身,会话标识:str,标识:str,标题:str)->object:
        '改这一路终端的显示名'
        return 自身._获取控制器().改标题(自身._智能体(会话标识),标识,标题)

    def 关闭宿主终端(自身,会话标识:str,标识:str)->object:
        '让宿主结束这一路终端'
        return 自身._获取控制器().关闭终端(自身._智能体(会话标识),标识)

    def 保持窗口(自身,会话标识:str,标识:str,信号:object)->object:
        '让宿主在窗口还开着时留住这一路终端'
        return 自身._获取控制器().保持终端(会话标识,标识,信号)

    def 附着终端(自身,会话标识:str,标识:str,信号:object)->object:
        '本进程的输入通道与帧生成器'
        return 自身._获取控制器().附着终端(自身._智能体(会话标识),标识)


class 客户端终端(服务):
    '按会话和出现查找。标签身份和终端身份分开。清理在后台进行'
    def __init__(自身,上下文:上下文,终端调用:本树终端调用):
        '挂上拆除，并对还没完成的关闭再试一次'
        super().__init__(上下文,'webTerminals')
        自身._上下文=上下文
        自身._终端调用=终端调用
        自身.关闭失败=[]#成功和进行中不进这张表
        自身._请求=终端关闭请求()#跨刷新还在的关闭意图
        自身._关闭中={}#身份到清理线程
        自身._关掉的身份=set()#这一页已经关闭的身份
        自身._已拆除=False
        自身._视图={}#会话到出现键到视图
        自身._绑定=终端绑定()
        自身._保持={}#会话到终端到窗口保持
        自身._释放中=set()
        自身._打开标签=()#侧栏给出的终端页

    def 读关闭失败(自身)->list:
        '当前失败通知。两次变化之间是同一个列表'
        return 自身.关闭失败

    def 接上页面(自身,页面:object):
        '挂载后读这一页记住的命令解释器和未完成关闭'
        接终端页(页面,自身._上下文)
        自身._请求.载入存储()
        for 请求 in 自身._请求.未完成():
            自身._关掉的身份.add(请求['id'])

        def 拆除效果()->object:
            '卸掉视图和保持，并等进行中的关闭'

            def 清理():
                '只清界面状态，不关宿主终端。失败返回，不抛'
                try:#拆除器不许把异常带出
                    自身._已拆除=True#之后不再开始新的清理
                    待拆=[]
                    for 出现表 in list(自身._视图.values()):
                        for 视图 in list(出现表.values()):
                            待拆.append(视图)
                    自身._视图.clear()
                    自身._绑定.清空()
                    保持列表=[]
                    for 会话保持 in list(自身._保持.values()):
                        for 保持 in list(会话保持.values()):
                            保持列表.append(保持)
                    自身._保持.clear()
                    for 视图 in 待拆:
                        视图.释放()#不等宿主关闭
                    for 保持 in 保持列表:
                        保持.释放()#这里要等消费者结束
                    for 线程 in list(自身._释放中):
                        线程.join()
                    for 线程 in list(自身._关闭中.values()):
                        线程.join()
                except Exception:#拆到一半也返回
                    return None
                return None

            return 清理#交给纤程

        自身._上下文.副作用(拆除效果,'ui-sidebar-terminal.views')
        for 请求 in 自身._请求.未完成():
            自身._清理(请求)#后台再试

    def 获取终端视图(自身,会话标识:str,出现键:str,内容标识:str,终端标识:str|None=None,命令解释器路径:str|None=None)->终端视图:
        '返回一次侧栏出现的稳定模型。内容标识才是持久键'
        出现表=自身._视图.get(会话标识)
        if 出现表 is None:
            出现表={}
            自身._视图[会话标识]=出现表
        视图=出现表.get(出现键)
        if 视图 is None:
            标识=终端标识 if 终端标识 is not None else 自身._绑定.获取(会话标识,内容标识)#恢复用绑定里的身份
            缺失则创建=标识 is None#没有旧身份才允许分配
            if 标识 is None:
                标识=str(uuid4())
            自身._绑定.设置(会话标识,内容标识,标识)

            def 保持就绪(信号:object):
                '输出附着前先等窗口保持确认'
                自身._获取或建立窗口保持(会话标识,标识).就绪(信号)

            视图=终端视图(自身._上下文,会话标识,自身._终端调用,标识,缺失则创建,命令解释器路径,保持就绪)
            出现表[出现键]=视图
            自身._对账保持()
            刷新线程=线程类(target=视图.刷新,daemon=True)#不挡住取出模型
            刷新线程.start()
        return 视图

    def 启动命令解释器(自身,会话标识:str,信号:object)->dict:
        '按需发现可启动的命令解释器，不分配 PTY'
        结果=自身._终端调用.列出命令解释器(会话标识,信号)
        上次=首选命令解释器()#浏览器记住的路径
        选中=None
        for 候选解释器 in 结果:
            if 候选解释器['path']==上次:
                选中=候选解释器['path']
                break
        if 选中 is None and len(结果)>0:#记住的路径现在用不了
            选中=结果[0]['path']
        return {'shells':结果,'selectedShell':选中}

    def 选择命令解释器(自身,解释器路径:str):
        '打开页签之前记住引导里选的命令解释器'
        记住命令解释器(解释器路径)

    def 关闭(自身,会话标识:str,出现键:str,内容标识:str,终端标识:str|None=None):
        '先保存关闭意图并立刻放掉标签。清理活过卸挂和刷新'
        出现表=自身._视图.get(会话标识)
        视图=None if 出现表 is None else 出现表.get(出现键)
        if 视图 is not None:
            标识=视图.标识
        elif 终端标识 is not None:
            标识=终端标识
        else:
            标识=自身._绑定.获取(会话标识,内容标识)
        if 标识 is None:
            return
        标题=出现键
        if 视图 is not None:
            快照=视图.读状态()
            if 快照.get('title') is not None:
                标题=快照['title']
        请求={'sessionId':会话标识,'id':标识,'title':标题}
        自身._关掉的身份.add(标识)
        自身._请求.保存(请求)
        自身._绑定.删除(会话标识,内容标识)
        if 出现表 is not None:
            出现表.pop(出现键,None)
            if len(出现表)==0:
                自身._视图.pop(会话标识,None)
        自身._清理(请求,视图)#后台关进程
        自身._对账保持()#放掉不再打开的保持

    def 保留标签(自身,标签列表:list):
        '对账这个窗口打开的终端出现，包括还没激活的已保存会话'
        自身._打开标签=tuple(标签列表)
        自身._对账保持()

    def 列出可恢复终端(自身,会话标识:str)->list:
        '查询宿主上还在、这一页没有拿着、也没有未完成关闭的终端'
        结果=自身._终端调用.列出终端(会话标识)
        持有=set()
        出现表=自身._视图.get(会话标识)
        if 出现表 is not None:
            for 视图 in 出现表.values():
                持有.add(视图.标识)
        关闭中=set()
        for 请求 in 自身._请求.未完成():
            关闭中.add(请求['id'])
        可恢复=[]
        for 信息 in 结果:
            标识=信息['id']
            if 标识 in 持有 or 标识 in 关闭中 or 标识 in 自身._关掉的身份:
                continue
            可恢复.append(信息)
        return 可恢复

    def 重试关闭(自身,标识:str):
        '再试一次已保存的关闭，不重新打开标签'
        记录=None
        for 请求记录 in 自身._请求.未完成():
            if 请求记录['id']==标识:
                记录=请求记录
                break
        if 记录 is not None:
            自身._清理(记录)

    def _获取或建立窗口保持(自身,会话标识:str,标识:str)->终端窗口保持:
        '获取或建立这个终端的窗口保持。失败的可以换一条'
        会话保持=自身._保持.get(会话标识)
        if 会话保持 is None:
            会话保持={}
            自身._保持[会话标识]=会话保持
        保持=会话保持.get(标识)
        if 保持 is None or 保持.已失败:
            if 保持 is not None:#旧的已经失败，先放开
                自身._释放保持(保持)
            保持=终端窗口保持(自身._终端调用,会话标识,标识)
            会话保持[标识]=保持
        return 保持

    def _对账保持(自身):
        '按打开的标签保留需要的保持，放掉其余'
        if 自身._已拆除:
            return#拆掉之后不再建新的保持
        需要={}
        for 标签 in 自身._打开标签:
            标识=自身._绑定.获取(标签['sessionId'],标签['contentId'])
            if 标识 is None or 标识 in 自身._关掉的身份:
                continue
            if 标签['sessionId'] not in 需要:
                需要[标签['sessionId']]=set()
            需要[标签['sessionId']].add(标识)
            视图=None
            出现表=自身._视图.get(标签['sessionId'])
            if 出现表 is not None:
                视图=出现表.get(标签['tabId'])
            已有信息=视图 is not None and 视图.读状态().get('info') is not None
            if 视图 is None or 已有信息:#休眠页或模型已经知道进程，都要保持
                会话保持=自身._保持.get(标签['sessionId'])
                if 会话保持 is None or 标识 not in 会话保持:
                    自身._获取或建立窗口保持(标签['sessionId'],标识)
        for 会话标识,会话保持 in list(自身._保持.items()):
            要的=需要.get(会话标识)
            for 标识,保持 in list(会话保持.items()):
                if 要的 is None or 标识 not in 要的:
                    会话保持.pop(标识,None)
                    自身._释放保持(保持)
            if len(会话保持)==0:
                自身._保持.pop(会话标识,None)

    def _释放保持(自身,保持:终端窗口保持):
        '后台放开一条窗口保持。失败只记警告'
        线程记录=释放线程()#跑起来之后才能摘掉自己

        def 执行释放():
            '释放并摘掉线程'
            try:#释放失败不向外抛
                保持.释放()
            except BaseException as 错误:
                自身.ctx.日志.警告('终端窗口保持释放失败',错误)
            finally:
                自身._释放中.discard(线程记录.线程)

        线程记录=替换(线程记录,线程=线程类(target=执行释放,daemon=True))
        自身._释放中.add(线程记录.线程)#先登记再启动，结束时才能把自己摘掉
        线程记录.线程.start()

    def _清理(自身,记录:dict,视图:终端视图|None=None):
        '后台关闭。成功和进行中没有通知'
        if 记录['id'] in 自身._关闭中 or 自身._已拆除:
            return
        留下=[失败记录 for 失败记录 in 自身.关闭失败 if 失败记录['id']!=记录['id']]#先摘掉这一路的旧失败
        自身.关闭失败=留下
        自身._上下文.广播('sidebar-terminal/close-failed')

        def 执行关闭():
            '关进程。终端已不存在就丢掉请求，否则记下失败'
            try:#有模型就让它关，否则只按身份关
                if 视图 is not None:
                    视图.关闭()#它自己调宿主关闭
                else:
                    自身._终端调用.关闭宿主终端(记录['sessionId'],记录['id'])
                自身._请求.移除(记录['id'])#宿主确认之后才忘掉
            except BaseException as 错误:
                拒绝=取终端控制器错误(错误)
                if isinstance(拒绝,终端不可用):#终端已经没了
                    自身._请求.移除(记录['id'])
                elif not 自身._已拆除:#页面还在才追加通知
                    自身.关闭失败=list(自身.关闭失败)+[{
                        'id':记录['id'],
                        'title':记录['title'],
                        'message':str(错误),
                    }]
                    自身._上下文.广播('sidebar-terminal/close-failed')
            finally:#视图流也要放，上面已经关过宿主
                if 视图 is not None:
                    视图.释放()
                自身._关闭中.pop(记录['id'],None)

        清理线程=线程类(target=执行关闭,daemon=True)#先建，表里才有它
        自身._关闭中[记录['id']]=清理线程
        清理线程.start()


def 装上终端视图(上下文:上下文,配置:object|None=None):
    '把终端视图装进这一棵树'
    客户端终端(上下文,本树终端调用(上下文))
    def 装页面接入():
        '每页到达时读这一页的存储'
        from ...ui_渲染器 import 挂载工具
        挂载工具.挂接上页面(上下文,上下文.webTerminals.接上页面,'ui-sidebar-terminal: 页面接上')
    装页面接入()
