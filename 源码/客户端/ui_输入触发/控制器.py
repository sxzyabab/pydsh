'一场会话的触发跟踪与生命周期。菜单状态和候选拉取分在相邻模块'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import re
lazy import unicodedata
lazy from ...上下文.文件引用 import 光标处活动令牌
lazy from .内核.菜单归约 import 菜单关闭,铺分组
lazy from .菜单状态 import 是空白,菜单状态
lazy from .候选与点选 import 候选与点选
if 仅类型检查:
    from .内核.触发约定 import 触发源记录

__all__=['触发控制器']

变化事件='input-trigger/changed'#菜单、页眉与词表变了，触发控制器广播


class 触发控制器(菜单状态,候选与点选):
    '一场会话的命中、菜单、候选拉取和点选。菜单与页眉的变化由 变化事件 告知，点选走 pick'
    def __init__(自身,依赖:dict):
        '作用域诞生时预热当时的名册，并订上词表'
        自身.依赖=依赖
        自身.上下文=依赖['actx']
        自身.菜单=dict(菜单关闭)#菜单归约后的整份状态
        自身.启动器源=None
        自身.页眉={}
        自身.词表={}#按触发字符合并的热词
        自身.命中=None#当前权威命中
        自身.已驳回=None#用户刚刚驳回的那一个词
        自身.已钻=False#这次菜单是下钻打开的
        自身.已拆除=False
        自身.词表拆除={}#触发源记录到退订
        投影=自身.投影()
        for 源 in 依赖['roster']['all']():
            预热=源.预热
            if 预热 is not None:
                预热(投影)
            自身.盯词表(源,投影)
        自身.刷新词表()

    def 设菜单(自身,下一:dict):
        '换一份菜单状态并广播'
        自身.菜单=下一
        自身.上下文.广播(变化事件)

    def 设启动器(自身,源名:str|None):
        '换一份启动器标记并广播'
        自身.启动器源=源名
        自身.上下文.广播(变化事件)

    def 设页眉(自身,表:dict):
        '换一份面包屑表并广播'
        自身.页眉=表
        自身.上下文.广播(变化事件)

    def 设词表(自身,表:dict):
        '换一份热词表并广播'
        自身.词表=表
        自身.上下文.广播(变化事件)

    def track(自身,草稿:str,光标:int,守卫:dict,草稿修订:int):
        '用草稿和光标检测触发，再驱动菜单'
        if 自身.已拆除:
            return
        启动中=自身.启动器源 is not None
        自身.清启动器()
        原始=None
        if 守卫['tier']!='frozen':#冻结时 / 和 @ 都不活
            艾特=光标处活动令牌(草稿,光标)#@ 可以是未闭合的引号路径
            if 艾特 is not None:
                起点=光标-len(艾特.前缀)
                非空白=re.search(r'\S',草稿)
                首个=-1 if 非空白 is None else 非空白.start()
                原始={
                    'trigger':'@',
                    'query':艾特.查询,
                    'quoted':艾特.引号,
                    'position':'leading' if 首个==起点 else 'inline',
                    'span':{'start':起点,'end':光标,'draftRev':0},#修订先占 0
                }
            else:
                #从光标向左认斜杠；词中间、连续斜杠和方案名后面的都不算
                下标=光标-1
                while 下标>=0:
                    字符=草稿[下标]
                    if 是空白(字符):
                        break
                    if 字符!='/' or 守卫['tier']=='claimed':
                        下标-=1
                        continue
                    可开=False
                    if 下标==0:
                        可开=True
                    else:
                        前一字=草稿[下标-1]
                        if 是空白(前一字):
                            可开=True
                        elif 前一字=='_' or unicodedata.category(前一字).startswith('L') or unicodedata.category(前一字).startswith('N'):
                            可开=False
                        elif 前一字=='/':#连续斜杠，URL 的第二条
                            可开=False
                        elif 前一字==':' and 下标>=2 and 是空白(草稿[下标-2]) is False:#方案名后面的斜杠
                            可开=False
                        else:
                            可开=True
                    if 可开 is not True:
                        下标-=1
                        continue
                    非空白=re.search(r'\S',草稿)
                    首个=-1 if 非空白 is None else 非空白.start()
                    原始={
                        'trigger':'/',
                        'query':草稿[下标+1:光标],
                        'quoted':False,#斜杠没有引号路径
                        'position':'leading' if 首个==下标 else 'inline',
                        'span':{'start':下标,'end':光标,'draftRev':0},
                    }
                    break
        if 原始 is None:
            if 启动中:#启动器刚打开，这一拍空跟踪不能把它关上
                return
            自身.命中=None
            if 守卫['tier']!='frozen':#冻结是提交自己的记账，不能把驳回解除
                自身.已驳回=None
            自身.归约({'type':'close'})
            return
        跨度=dict(原始['span'])
        跨度['draftRev']=草稿修订
        命中=dict(原始)
        命中['span']=跨度
        if 启动中:
            自身.已驳回=None#早先的驳回不能压住新的一次意图
        #还是刚才驳回的那个词就保持关闭；查询没变也不重拉
        if 自身.已驳回 is not None:
            驳回=自身.已驳回
            同一=(驳回['trigger']==命中['trigger'] and 驳回['query']==命中['query'] and 驳回['quoted']==命中['quoted'] and 驳回['start']==命中['span']['start'] and 驳回['end']==命中['span']['end'])#同一个词、同一段查询
            if 同一 is not True:
                自身.已驳回=None
            else:
                自身.命中=命中#跨度可以更新，菜单保持关闭
                return
        前=自身.菜单
        相同=启动中 is not True and 前['open'] is True and 前['hit'] is not None and 前['hit']['trigger']==命中['trigger'] and 前['hit']['query']==命中['query'] and 前['hit']['quoted']==命中['quoted'] and 前['hit']['span']['start']==命中['span']['start'] and 前['hit']['span']['end']==命中['span']['end']#查询和跨度都没变
        自身.命中=命中
        if 相同:
            return
        名册=自身.依赖['roster']['sources'](命中['trigger'])
        if len(名册)==0:
            自身.归约({'type':'close'})
            return
        if 启动中 or 前['open'] is not True or 前['hit'] is None or 前['hit']['trigger']!=命中['trigger']:#新开，或换成另一个触发字符
            自身.设菜单(铺分组(自身.菜单,名册))
        自身.归约({'type':'hit','hit':命中})
        自身.刷新页眉(命中,名册)
        自身.拉候选(命中,名册)

    def toggleSource(自身,源名:str,命中:dict):
        '只打开一个已登记的源。再点同一个源就关掉'
        if 自身.已拆除:
            return
        if 自身.启动器源==源名 and 自身.菜单['open'] is True:
            自身.dismiss()
            return
        匹配=None
        for 项 in 自身.依赖['roster']['sources'](命中['trigger']):
            if 项.源名==源名:
                匹配=项
                break
        if 匹配 is None:
            自身.dismiss()
            return
        自身.命中=命中
        自身.设启动器(源名)
        自身.设菜单(铺分组(自身.菜单,[匹配]))
        自身.归约({'type':'hit','hit':命中})
        自身.刷新页眉(命中,[匹配])
        自身.拉候选(命中,[匹配])

    def onSpace(自身)->bool:
        '空格时问各个源。输入真的应用了认领或插入才返回 True'
        命中=自身.命中
        if 自身.已拆除 or 命中 is None or 命中['position']!='leading':
            return False
        令牌=命中['trigger']+命中['query']
        投影=自身.投影()
        for 源 in 自身.依赖['roster']['sources'](命中['trigger']):
            匹配=源.空格裁决
            if 匹配 is None:
                continue
            结果=匹配(投影,令牌)
            if 结果 is None:
                continue
            if 结果=='handled':
                return True
            return 自身.执行(结果,命中['span'])
        return False

    def sourceRemoved(自身,来源:触发源记录):
        '源拆掉时丢掉它的菜单组，并把它从词表里拿掉'
        菜单状态=自身.菜单
        if 菜单状态['open'] is True and 菜单状态['hit'] is not None and 菜单状态['hit']['trigger']==来源.触发字符:
            自身.归约({'type':'source-failed','generation':菜单状态['generation'],'source':来源.源名})
        退订=自身.词表拆除.pop(来源,None)
        if 退订 is not None:
            退订()
        自身.刷新词表()

    def sourceAdded(自身,来源:触发源记录):
        '晚登记的源也要预热，并折进当前词表'
        投影=自身.投影()
        预热=来源.预热
        if 预热 is not None:
            预热(投影)
        自身.盯词表(来源,投影)
        自身.刷新词表()

    def dismiss(自身):
        '从外面关掉菜单，例如指针点在编写区外'
        if 自身.已拆除:
            return
        自身.记下驳回()
        自身.归约({'type':'close'})

    def refreshOpenMenu(自身):
        '不改命中和可见行，把当前开着的菜单再拉一次'
        if 自身.已拆除 or 自身.菜单['open'] is not True or 自身.命中 is None:
            return
        启动=自身.启动器源
        名册=[]
        for 源 in 自身.依赖['roster']['sources'](自身.命中['trigger']):
            if 启动 is None or 源.源名==启动:
                名册.append(源)
        if len(名册)==0:
            return
        自身.拉候选(自身.命中,名册)

    def dispose(自身):
        '作用域拆掉时关上'
        自身.已拆除=True
        自身.归约({'type':'close'})
        自身.命中=None
        for 退订 in list(自身.词表拆除.values()):
            退订()
        自身.词表拆除.clear()

    def 执行(自身,结果:object,跨度:dict)->bool:
        '经作用域上的斜杠输入事件应用结果。输入真的写下了才是 True'
        作用域=自身.依赖['actx']
        if 结果 is None or 结果=='handled':#没有要写的，或源已经自己处理
            return False
        if isinstance(结果,dict) and 'claim' in 结果:
            return 作用域.首个结果(作用域,'slash/input-begin-command',{'claim':结果['claim'],'span':跨度}) is True
        if isinstance(结果,dict) and 'text' in 结果:
            载荷={'text':结果['text'],'span':跨度}
            if 结果.get('continue') is True:#还要继续编辑
                载荷['continue']=True
            return 作用域.首个结果(作用域,'slash/input-insert-text',载荷) is True
        return 作用域.首个结果(作用域,'slash/input-insert-reference',{'reference':结果['insert'],'span':跨度}) is True
