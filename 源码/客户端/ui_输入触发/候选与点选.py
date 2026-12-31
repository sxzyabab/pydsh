'候选拉取、引用编解码与点选落定。控制器靠混入块拿走这一组方法'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .异常 import 输入触发错误
if 仅类型检查:
    from .内核.触发约定 import 触发源记录

__all__=['候选与点选']

class 候选与点选:
    '从源拉候选、把点选交回源的混入块。不带状态'
    def pick(自身,源名:str,下标:int,动作:str='pick'):
        '把点中的候选交给源，再执行认领或插入'
        态=自身.菜单
        命中=自身.命中
        if 自身.已拆除 or 态['open'] is not True or 命中 is None:
            return
        组=None
        for 项 in 态['groups']:
            if 项['source']==源名:
                组=项
                break
        候选=None
        if 组 is not None and 组['status']=='ready' and 0<=下标<len(组['items']):
            候选=组['items'][下标]
        if 候选 is None:
            return
        源=None
        for 项 in 自身.依赖['roster']['sources'](命中['trigger']):
            if 项.源名==源名:
                源=项
                break
        if 源 is None:
            return
        自身.落定(源,候选,命中,动作)

    def pickCrumb(自身,源名:str,下标:int):
        '点页眉上的一节，走和下钻同一条结果'
        命中=自身.命中
        if 自身.已拆除 or 自身.菜单['open'] is not True or 命中 is None:
            return
        屑列=自身.页眉.get(源名)
        屑=None
        if 屑列 is not None and 0<=下标<len(屑列):
            屑=屑列[下标]
        if 屑 is None or 屑.get('current') is True:
            return
        源=None
        for 项 in 自身.依赖['roster']['sources'](命中['trigger']):
            if 项.源名==源名:
                源=项
                break
        if 源 is None:
            return
        自身.落定(源,{'name':屑['label'],'value':屑['value']},命中,'drill')

    def arbitrate(自身,键名:str,合成中:bool)->str:
        '菜单打开时裁决按键。pass、consumed 或 pick-highlighted'
        if 合成中 or 自身.已拆除:
            return 'pass'
        态=自身.菜单
        if 态['open'] is not True:
            return 'pass'
        #方向键只移高亮；Esc 驳回这个词；Tab 在可下钻的行上继续钻
        if 键名=='up':
            自身.归约({'type':'move','dir':-1})
            return 'consumed'
        if 键名=='down':
            自身.归约({'type':'move','dir':1})
            return 'consumed'
        if 键名=='escape' or 键名=='tabBack':
            自身.记下驳回()
            自身.归约({'type':'close'})
            return 'consumed'
        if 键名=='enter':
            if 态['highlight'] is None:
                return 'pass'
            组=None
            for 项 in 态['groups']:
                if 项['source']==态['highlight'].高亮源:
                    组=项
                    break
            if 组 is None or 组['status']!='ready':#还在等，不点旧行，也不提交
                return 'consumed'
            自身.pick(态['highlight'].高亮源,态['highlight'].下标)
            return 'pick-highlighted'
        if 键名=='tab':
            if 态['highlight'] is None:
                return 'pass'
            组=None
            for 项 in 态['groups']:
                if 项['source']==态['highlight'].高亮源:
                    组=项
                    break
            if 组 is None or 组['status']!='ready':
                return 'consumed'#吃掉，不把焦点移走
            行节点=None
            if 0<=态['highlight'].下标<len(组['items']):
                行节点=组['items'][态['highlight'].下标]
            if 行节点 is None:
                return 'pass'
            if 行节点.get('drill') is True:
                自身.pick(态['highlight'].高亮源,态['highlight'].下标,'drill')
                return 'consumed'#菜单还开着
            自身.pick(态['highlight'].高亮源,态['highlight'].下标)
            return 'pick-highlighted'
        return 'pass'#不认识的键交给浏览器

    def serializeReference(自身,源名:str,引用:object,信号:object)->str:
        '把一处引用交给拥有源的编解码。没有编解码就抛出'
        拥有=None
        for 源 in 自身.依赖['roster']['all']():
            if 源.源名==源名:
                拥有=源
                break
        编解码=None if 拥有 is None else 拥有.编解码
        if 编解码 is None:
            raise 输入触发错误('slash: no serializer for reference source "'+源名+'"')#不能降成剪贴板文本
        return 编解码.序列化(引用,信号)

    def openReference(自身,源名:str|None,引用:dict)->bool:
        '把引用框交给拥有源，或把可编辑词交给当前词表里的源'
        if 自身.已拆除:
            return False
        会话=自身.投影()
        for 拥有 in 自身.依赖['roster']['all']():
            if 源名 is None:
                原文=引用['ref']
                触发符=拥有.触发字符
                词表=拥有.词表
                名字=None
                if isinstance(触发符,str) and 原文.startswith(触发符) and 词表 is not None:#前缀对上，并且源有词表
                    名字=词表(会话)
                匹配=名字 is not None and 原文[1:] in 名字#去掉触发字符后在词表里
            else:
                匹配=拥有.源名==源名
            打开=拥有.打开引用
            if 匹配 and 打开 is not None and 打开(会话,引用):
                自身.dismiss()
                return True
        return False

    def adjudicate(自身,输入行:str,信号:object,信封:dict)->object|None:
        '回车时按登记顺序问 matchEnter。第一个有结果的赢'
        投影=自身.投影()
        for 源 in 自身.依赖['roster']['all']():
            匹配=源.回车裁决
            触发符=源.触发字符
            if 匹配 is None or not isinstance(触发符,str) or 输入行.startswith(触发符) is not True:#不参加，或行首不是它的字符
                continue
            结果=匹配(投影,输入行,信号,信封)
            if 结果 is not None:
                return 结果
        return None

    def resolveClaim(自身,令牌:str,信号:object)->dict|None:
        '按登记顺序问 matchClaim。只回答认领，不执行'
        投影=自身.投影()
        for 源 in 自身.依赖['roster']['all']():
            匹配=源.认领裁决
            触发符=源.触发字符
            if 匹配 is None or not isinstance(触发符,str) or 令牌.startswith(触发符) is not True:#不参加，或令牌不是它的
                continue
            认领=匹配(投影,令牌,信号)
            if 认领 is not None:
                return 认领
        return None

    def 刷新词表(自身):
        '重新问每个有词表的源，按触发字符合并后发布'
        投影=自身.投影()
        卷={}
        for 源 in 自身.依赖['roster']['all']():
            取词=源.词表
            if 取词 is None:
                continue
            try:#一个源失败不能挡住其余
                名字=取词(投影)
            except Exception as 错误:
                自身.依赖['actx'].日志.错误('[ui-input-trigger] source "'+str(源.源名)+'" lexicon failed:',错误)
                continue
            if 名字 is None:
                continue
            触发符=源.触发字符
            已有=卷.get(触发符)
            if 已有 is None:
                卷[触发符]=list(名字)
            else:
                卷[触发符]=list(已有)+list(名字)
        自身.设词表(卷)

    def 盯词表(自身,来源:触发源记录,投影:dict):
        '把这一源的词表失效接到刷新上。没有钩子的源不订'
        if 来源.词表 is None or 来源.订阅词表 is None:
            return
        def 失效():
            '词表变了就重发。开着的菜单等这一轮通知都走完再拉'
            自身.刷新词表()
            命中=自身.命中
            if 命中 is None or 自身.菜单['open'] is not True or 命中['trigger']!=来源.触发字符:#菜单没开着这个字符
                return
            def 稍后():
                '等同一轮失效都处理完，再按当时的名册重拉'
                if 自身.已拆除 or 自身.命中 is not 命中 or 自身.菜单['open'] is not True:#已经换了或关上了
                    return
                自身.拉候选(命中,自身.依赖['roster']['sources'](命中['trigger']))
            页面=自身.依赖['服务'].页面
            if 页面 is None:
                raise 输入触发错误('调用方没有传入页面')
            页面.queueMicrotask(稍后)#排到这一轮之后
        自身.词表拆除[来源]=来源.订阅词表(投影,失效)

    def 拉候选(自身,命中:dict,名册:list):
        '按这一代命中拉候选'
        世代=自身.菜单['generation']
        投影=自身.投影()
        for 源 in 名册:
            取候选=源.候选
            try:#失败就摘掉这一组
                项=取候选(投影,{
                    'query':命中['query'],
                    'quoted':命中['quoted'],
                    'position':命中['position'],
                    'drilled':自身.已钻,
                    'signal':None,#不取消
                })
            except Exception as 错误:
                自身.依赖['actx'].日志.错误('[ui-input-trigger] source "'+str(源.源名)+'" candidates failed:',错误)
                自身.归约({'type':'source-failed','generation':世代,'source':源.源名})
                continue
            自身.归约({'type':'source-settled','generation':世代,'source':源.源名,'items':项})

    def 落定(自身,来源:触发源记录,候选:dict,命中:dict,动作:str):
        '把候选或面包屑交给源。下钻是唯一还让菜单开着的点选'
        选定=来源.点选
        结果=选定({
            'candidate':候选,
            'session':自身.投影(),
            'position':命中['position'],
            'via':'menu',
            'action':动作,
            'span':命中['span'],
        })
        if 动作=='pick':#落定是对这个词的决定
            自身.记下驳回()
        自身.归约({'type':'close'})#先关上，归约自己的清理不能清掉下面的下钻标记
        自身.已钻=动作=='drill'#下钻才记。同步的编辑可能马上再进 track
        if 自身.执行(结果,命中['span']) is not True:#编辑被拒绝，草稿没变
            自身.已钻=False#不能让页眉停在没下去的目录上
