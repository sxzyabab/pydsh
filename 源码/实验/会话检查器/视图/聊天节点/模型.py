'对话表的顺序跟根引用和分组成员走，不跟行里的数据走'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..格式 import 检查器预览工具
if 仅类型检查:
    from .....依赖.cordis import 上下文
lazy from ..表格模型 import 检查器记录源
lazy from .对象 import 聊天对象索引

列字段=('key','kind')#摘要里不再重复表格已经显示的列
聊天模型变了='inspector/chat-changed'#本模型结构变化时广播

class 聊天节点模型:
    '看结构变化。可见行再各自看自己的节点或分组'
    def __init__(自身,上下文:上下文,绑定:object,寿命:上下文):
        '绑定是被检查会话已有的对话。寿命是会话作用域，用来拆快照订阅'
        自身.上下文=上下文
        自身.绑定=绑定
        自身.事实名=聊天模型变了
        自身.行列表=()#稳定的空顺序
        自身.记录源表={}
        自身.条目=None
        自身.顺序=None
        自身.键列表=None
        自身.锚列表=None
        自身.节点仓=None
        自身.分组视图=None
        自身.断开=None
        自身.目标={}
        自身.索引=聊天对象索引(绑定)
        自身.绑定.activate('chat')
        自身.断开=自身.绑定.订快照(自身.刷新)
        自身.刷新(True)
        def 拆():
            '会话作用域结束时退掉快照'
            自身.拆除()
        寿命.副作用(拆,'session-inspector: chat model')#跟着会话走

    def 读修订(自身)->object:
        '对象树用来判断对话快照是否换代'
        return 自身.绑定.读快照()

    def 对象(自身,会话标识:object)->dict:
        '把对象引用和行坐标绑到这个会话'
        def 引用(原值:object)->dict|None:
            '按原对象找命名引用，并补上表格行键'
            找到=自身.索引.引用(原值)
            if 找到 is None:
                return None
            命中行=None
            for 行键,坐标 in 自身.目标.items():
                目标=找到['target']
                if 目标.get('nodeKey') is not None:
                    if 坐标.get('nodeKey')==目标.get('nodeKey') and (目标.get('groupPart') is None or 坐标.get('groupPart')==目标.get('groupPart')):
                        命中行=(行键,坐标)
                        break
                elif 目标.get('groupKey') is not None and 坐标.get('groupKey')==目标.get('groupKey'):
                    命中行=(行键,坐标)
                    break
            结果=dict(找到)
            if 命中行 is not None:
                结果['rowKey']=命中行[0]
            return 结果
        def 行引用(行键:str)->dict|None:
            '这一行的引用，坐标用表格上的那一份'
            记录源=自身.行记录(行键)
            快照=None if 记录源 is None else 记录源.读快照()
            原值=None if not isinstance(快照,dict) else 快照.get('value')
            if 原值 is None or isinstance(原值,(str,int,float,bool)):
                return None
            找到=引用(原值)
            坐标=自身.目标.get(行键)
            if 找到 is None or 坐标 is None:
                return None
            结果=dict(找到)
            结果['rowKey']=行键
            结果['target']=坐标
            return 结果
        return {'sessionId':会话标识,'reference':引用,'row':行引用}

    def 读快照(自身)->object:
        '当前铺平的分组和节点顺序'
        return 自身.行列表

    def 变了(自身,键:str|None=None):
        '一次写入广播一次。键给记录源过滤用'
        自身.上下文.广播(聊天模型变了,自身,键)

    def 选取(自身,目标:dict)->str|None:
        '在当前表里匹配，折叠的子行也算'
        自身.刷新(True)
        条目=list(自身.目标.items())
        if 目标.get('nodeKey') is not None:
            节点行=[]
            for 行键,记录行 in 条目:
                if 记录行.get('nodeKey')==目标.get('nodeKey'):
                    节点行.append((行键,记录行))
            精确=None
            for 行键,记录行 in 节点行:
                if 记录行.get('groupPart')==目标.get('groupPart'):
                    精确=(行键,记录行)
                    break
            if 精确 is None and len(节点行)>0:
                精确=节点行[0]
            if 精确 is not None:
                return 精确[0]
        if 目标.get('groupKey') is not None:
            for 行键,记录行 in 条目:
                if 记录行.get('groupKey')==目标.get('groupKey') and 记录行.get('nodeKey') is None:
                    return 行键
        if 目标.get('turn') is None:
            return None
        回合行=[]
        for 行键,记录行 in 条目:
            if 记录行.get('turn')==目标.get('turn'):
                回合行.append((行键,记录行))
        if len(回合行)==0:
            return None
        if 目标.get('step') is None:
            return 回合行[0][0]
        for 行键,记录行 in 回合行:
            if 记录行.get('step')==目标.get('step'):
                return 行键
        return 回合行[0][0]

    def 订(自身,监听:可调用)->object:
        '行记录源按本模型的变化通知。订阅挂在模型自己的广播上'
        def 变化(模型:object,键:str|None=None):
            '只收本模型的广播'
            if 模型 is 自身:
                监听()
        return 自身.上下文.监听(聊天模型变了,变化)

    def 拆除(自身):
        '会话作用域结束，退掉对话快照'
        if 自身.断开 is not None:
            自身.断开()
        自身.断开=None

    def 行记录(自身,行键:str)->object:
        '已加载的行才有记录源。不因此增加订阅'
        return 自身.记录源表.get(行键)

    def 刷新(自身,强制:bool=False):
        '节点顺序、锚或分组根变了才重排。分组存储换代时丢掉旧源'
        #键、锚、顺序和分组根都没变就跳过
        快照=自身.绑定.读快照()
        视图=快照.视图面
        聊天=视图.get('chat')
        分组=视图.grouped('chat')
        节点=None
        if isinstance(聊天,dict) and 聊天.get('nodes') is not None:
            节点=聊天['nodes'].values()
        if 节点 is None:
            同键=自身.键列表 is None
        else:
            同键=自身.键列表 is not None and 自身.锚列表 is not None and len(节点)==len(自身.键列表)
            if 同键:
                for 下标,一项 in enumerate(节点):
                    if 一项.get('key')!=自身.键列表[下标] or 一项.get('anchorSeq')!=自身.锚列表[下标]:
                        同键=False
                        break
        顺序=聊天.get('order') if isinstance(聊天,dict) else None
        分组条目=None if 分组 is None else 分组.entries
        节点仓=聊天.get('nodes') if isinstance(聊天,dict) else None
        if not 强制 and 顺序 is 自身.顺序 and 节点仓 is 自身.节点仓 and 同键 and 分组 is 自身.分组视图 and 分组条目 is 自身.条目:
            return
        自身.顺序=顺序
        自身.条目=分组条目
        if 节点 is None:
            自身.键列表=None
            自身.锚列表=None
        else:
            自身.键列表=[一项.get('key') for 一项 in 节点]
            自身.锚列表=[一项.get('anchorSeq') for 一项 in 节点]

        #仓库身份变了才清空记录源，坐标表每次重写
        if 分组 is not 自身.分组视图:
            自身.记录源表.clear()
        自身.分组视图=分组
        if isinstance(聊天,dict) and 聊天.get('nodes') is not 自身.节点仓:
            自身.记录源表.clear()
        自身.节点仓=节点仓
        自身.目标.clear()
        行列表=[]

        def 加节点(条目:dict,父键:str|None=None):
            '放一个节点行，并在还没有源时接上节点投影'
            行键='node:'+str(条目.get('key'))+':'+str(条目.get('groupPart') or '')#部位不同是不同行
            位置=None
            if isinstance(聊天,dict) and 聊天.get('nodes') is not None:
                节点值=聊天['nodes'].get(条目.get('key'))
                if isinstance(节点值,dict):
                    位置=节点值.get('location')
            回合=None
            步骤号=None
            if isinstance(位置,dict) and 位置.get('kind') in ('turn','step') and isinstance(位置.get('turn'),dict):
                回合=位置['turn'].get('turn')
            if isinstance(位置,dict) and 位置.get('kind')=='step' and isinstance(位置.get('step'),dict):
                步骤号=位置['step'].get('step')
            坐标={'nodeKey':条目.get('key')}
            if 条目.get('groupPart') is not None:
                坐标['groupPart']=条目.get('groupPart')
            if 回合 is not None:
                坐标['turn']=回合
            if 步骤号 is not None:
                坐标['step']=步骤号
            自身.目标[行键]=坐标
            记录行={'key':行键,'depth':0 if 父键 is None else 1}
            if 父键 is not None:
                记录行['parent']=父键
            行列表.append(记录行)

            #部位和节点键先取出，后面的投影才不会串到下一行
            if 行键 not in 自身.记录源表 and isinstance(聊天,dict) and 聊天.get('nodes') is not None:
                部位=条目.get('groupPart')#闭包里的部位
                def 投影(节点:object,组分:object=部位)->dict:
                    '节点预览。有部位时身份带上部位'
                    节点位置=节点.get('location') if isinstance(节点,dict) else None
                    if isinstance(节点位置,dict) and 节点位置.get('kind')=='step' and isinstance(节点位置.get('turn'),dict) and isinstance(节点位置.get('step'),dict):
                        地点=str(节点位置['turn'].get('turn'))+'/'+str(节点位置['step'].get('step'))
                    elif isinstance(节点位置,dict) and 节点位置.get('kind')=='turn' and isinstance(节点位置.get('turn'),dict):
                        地点=str(节点位置['turn'].get('turn'))
                    elif isinstance(节点位置,dict):
                        地点=str(节点位置.get('kind') or '')
                    else:
                        地点=''
                    记录={'type':节点.get('kind'),'identity':节点.get('key'),'location':地点,'value':节点,'summary':检查器预览工具.检查器预览(节点,列字段)}
                    if 组分 is not None:
                        记录=dict(记录)
                        记录['identity']=str(节点.get('key'))+'#'+str(组分)
                    return 记录
                节点键=条目.get('key')#闭包里的节点键

                def 读节点(键:object=节点键)->object:
                    '再读这个键的当前节点'
                    当前=自身.对话()
                    节点仓库=None if not isinstance(当前,dict) else 当前.get('nodes')
                    if 节点仓库 is None:
                        return None
                    return 节点仓库.get(键)
                节点源=检查器记录源(读节点,自身.订,投影)
                自身.记录源表[行键]=节点源

        #先按根锚插入没列出的节点，再放分组和成员
        根条目=分组条目
        if 根条目 is None and isinstance(聊天,dict) and isinstance(聊天.get('order'),list):
            根条目=[{'kind':'node','key':顺序键} for 顺序键 in 聊天.get('order')]
        if 根条目 is None:
            根条目=[]
        已含=set()
        锚点=[]
        for 根项 in 根条目:
            if isinstance(根项,dict) and 根项.get('kind')=='node':
                成员=[根项]
            elif 分组 is not None and isinstance(根项,dict):
                组快照=分组.组(根项.get('key'))
                成员=组快照.get('members') if isinstance(组快照,dict) else []
            else:
                成员=[]
            最小锚=None
            for 成员项 in 成员 or []:
                if not isinstance(成员项,dict):
                    continue
                已含.add(成员项.get('key'))
                序号=None
                if isinstance(聊天,dict) and 聊天.get('nodes') is not None:
                    节点值=聊天['nodes'].get(成员项.get('key'))
                    if isinstance(节点值,dict):
                        序号=节点值.get('anchorSeq')
                if 序号 is not None:
                    最小锚=序号 if 最小锚 is None else min(最小锚,序号)
            锚点.append(最小锚)
        未列=[]
        for 一项 in 节点 or []:
            if 一项.get('key') not in 已含:
                未列.append(一项)
        def 未列键(未列项:dict)->tuple:
            '先按锚序号，再按节点键'
            return (未列项.get('anchorSeq') or 0,str(未列项.get('key')))
        未列.sort(key=未列键)
        未列下标=0

        def 补未列(界限锚:object):
            '把锚不大于界限的未列节点插到当前位置'
            nonlocal 未列下标
            while 未列下标<len(未列):
                一项=未列[未列下标]
                if 界限锚 is not None and (一项.get('anchorSeq') or 0)>界限锚:
                    break
                加节点({'key':一项.get('key')})
                未列下标=未列下标+1

        for 下标,根项 in enumerate(根条目):
            界限锚=锚点[下标] if 下标<len(锚点) else None
            if 界限锚 is not None:
                补未列(界限锚)
            if not isinstance(根项,dict):
                continue
            if 根项.get('kind')=='node':
                加节点(根项)
                continue
            行键='group:'+str(根项.get('key'))
            自身.目标[行键]={'groupKey':根项.get('key')}
            组键=根项.get('key')#闭包里的组键
            当前组=分组.组(组键)
            行列表.append({'key':行键,'depth':0})
            if 行键 not in 自身.记录源表:
                def 投影组(分组值:dict,组键:str=行键)->dict:
                    '分组预览'
                    return {'type':'group','identity':分组值.get('key'),'location':'','value':分组值,'summary':检查器预览工具.检查器预览(分组值,列字段)}

                def 读组(键:object=组键)->object:
                    '再读当前分组存储里的这一组'
                    当前快照=自身.绑定.读快照()
                    当前视图=当前快照.视图面
                    当前分组=当前视图.grouped('chat')
                    if 当前分组 is None:
                        return None
                    return 当前分组.组(键)
                记录源=检查器记录源(读组,自身.订,投影组)
                自身.记录源表[行键]=记录源
            for 成员 in (当前组.get('members') if isinstance(当前组,dict) else []) or []:
                if isinstance(成员,dict):
                    加节点(成员,行键)
        补未列(None)#剩下的未列节点
        已有行键=set(记录行['key'] for 记录行 in 行列表)
        for 旧键 in list(自身.记录源表.keys()):
            if 旧键 not in 已有行键:
                del 自身.记录源表[旧键]
        自身.行列表=行列表
        自身.变了()
