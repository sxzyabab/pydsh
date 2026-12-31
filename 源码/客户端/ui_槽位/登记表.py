'普通槽、可复用工厂和活拓扑的登记表'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from ...工具.线程调度 import 线程调度器#零延迟复用唯一排程，本包不自建队列
lazy from .异常 import 槽位错误#登记与声明失败

空条目=tuple()#未声明和塌缩后必须仍是同一份空台账


class 登记表工具:
    '槽位登记时的标签、优先级与可选字段'

    @staticmethod
    def 解析槽标签(标签:object)->object:
        '读取时解析列表标签。函数则调用，其余原样返回'
        if callable(标签):
            return 标签()
        return 标签

    @staticmethod
    def 读取优先级(字段表:dict)->object:
        '缺省按 0。0 能占一格，不是未填写'
        if 'priority' in 字段表 and 字段表['priority'] is not None:
            return 字段表['priority']
        return 0

    @staticmethod
    def 登记方后缀(选项:dict)->str:
        '空登记方不写进声明者句子。句子格式跟上游诊断文本一致'
        if 'registrant' not in 选项:
            return ''
        登记方=选项['registrant']
        if 登记方 is None or 登记方=='':
            return ''
        return f' ({登记方})'

    @staticmethod
    def 写入有值字段(来源:dict,键:str,目标:dict):
        '缺键或值为 None 时不写。上游缺省字段不出现在记录里'
        if 键 in 来源 and 来源[键] is not None:
            目标[键]=来源[键]


class 槽位登记表:
    'root 槽是唯一先验声明，构造时播种为 single/root'
    def __init__(自身):
        '播种 root。此时没有订阅者，不发变更'
        自身.记录表={}#槽键到记录。创建后不删，版本才单调
        自身.工厂表={}#工厂名到记录。创建后不删
        自身.变更监听=set()
        自身.待通知记录={}#槽键到记录；记录不删，重复变更不改排队顺序
        自身.已排登记通知=False
        自身.条目错误监听=set()
        根记录=自身.取记录('root')
        根记录['spec']={'kind':'single','scope':'root'}
        根记录['declaredBy']='内置'
        根记录['declarationEpoch']=1

    def 登记工厂(自身,选项:dict,组件:object)->可调用:
        '登记一条可复用工厂。已有定义或子槽冲突则失败。返回拆除器'
        名称=选项['name']
        记录=自身.取工厂记录(名称)
        if 记录['definition'] is not None:
            raise 槽位错误(f'槽工厂"{名称}"已经定义过了')
        if 'children' in 选项 and 选项['children'] is not None:
            子表=选项['children']
        else:
            子表=None
        #子槽还没被别人声明才能收下。注入和登记方有值才写进定义
        自身.拒绝已被声明的子槽(子表)
        作用域=选项['scope']
        定义={'name':名称,'component':组件,'scope':作用域}
        if 子表 is not None:
            定义['children']=子表
        登记表工具.写入有值字段(选项,'inject',定义)
        登记表工具.写入有值字段(选项,'slots',定义)
        登记表工具.写入有值字段(选项,'registrant',定义)
        登记表工具.写入有值字段(选项,'存储',定义)
        记录['definition']=定义
        自身.排工厂定义通知(记录)
        自身.提交子槽声明(子表,f'工厂"{名称}"{登记表工具.登记方后缀(选项)}',f'factory:{名称}')

        def 拆除():
            '幂等。定义已换或已拆则空操作'
            if 记录['definition'] is not 定义:
                return
            记录['definition']=None
            自身.排工厂定义通知(记录)
            if 'children' in 定义:
                定义子表=定义['children']
            else:
                定义子表=None
            自身.拆除子槽(定义子表)
        return 拆除

    def 取工厂(自身,名称:str)->dict|None:
        '读取已登记工厂定义。缺席为 None'
        if 名称 not in 自身.工厂表:
            return None
        return 自身.工厂表[名称]['definition']

    def 工厂版本(自身,名称:str)->int:
        '工厂定义的单调版本。没碰过为 0'
        if 名称 not in 自身.工厂表:
            return 0
        return 自身.工厂表[名称]['version']

    def 订阅工厂(自身,名称:str,回调:可调用)->可调用:
        '订阅工厂定义的登记寿命。每次变更各排一次微任务'
        记录=自身.取工厂记录(名称)
        记录['listeners'].add(回调)

        def 退订():
            '之后的定义变更不再叫它'
            记录['listeners'].discard(回调)
        return 退订

    def 工厂仍存活(自身,定义:dict)->bool:
        '保留的工厂定义是否仍是当前这一份'
        名称=定义['name']
        if 名称 not in 自身.工厂表:
            return False
        return 自身.工厂表[名称]['definition'] is 定义

    def 保留工厂出现(自身,定义:dict,出现:object)->可调用|None:
        '按定义登机一次工厂出现。定义已换或已拆时返回空，调用方按没有保留处理'
        名称=定义['name']
        记录=自身.取工厂记录(名称)
        if 记录['definition'] is not 定义:
            return None
        在册=记录['occurrences']
        在册.add(出现)
        已撤=[False]

        def 释放():
            '幂等。重复调用是空操作'
            if 已撤[0]:
                return
            已撤[0]=True
            在册.discard(出现)
        return 释放

    def 登记(自身,选项:dict,组件:object)->可调用:
        '向已声明的槽贡献一条。未声明、同格同优先级或基数不符则失败。返回拆除器'
        名称=选项['name']
        if 名称 in 自身.记录表:
            记录=自身.记录表[名称]
        else:
            记录=None
        if 记录 is None or 记录['spec'] is None:
            raise 槽位错误(f'槽"{名称}"未声明（必须由上级条目的子槽声明表声明）')
        规格=记录['spec']
        优先级=登记表工具.读取优先级(选项)

        def 占用提示(占用者:dict)->str:
            '点名这一格上的优先级和占用者'
            if 'registrant' in 占用者 and 占用者['registrant'] is not None:
                点名=f'（由 {占用者["registrant"]} 登记）'
            else:
                点名=''
            return f'在优先级 {优先级}{点名} — 换一个优先级登记即可遮蔽（优先级低的先渲染）'

        #同格只在完全相同的优先级上失败，不同优先级可以遮蔽
        种类=规格['kind']
        台账=list(记录['entries'])
        if 种类=='single':
            for 已有条目 in 台账:
                if 登记表工具.读取优先级(已有条目['options'])==优先级:
                    raise 槽位错误(f'单值槽"{名称}"已经有一条登记 {占用提示(已有条目)}')
        elif 种类=='keyed':
            if 'key' not in 选项 or 选项['key'] is None:
                raise 槽位错误(f'按键槽"{名称}"缺少 options.key')
            键值=选项['key']
            for 已有条目 in 台账:
                已有形状=已有条目['options']
                if 'key' in 已有形状:
                    已有键=已有形状['key']
                else:
                    已有键=None
                if 已有键==键值 and 登记表工具.读取优先级(已有形状)==优先级:
                    raise 槽位错误(f'按键槽"{名称}"中键为"{键值}"的条目已经有一条登记 {占用提示(已有条目)}')
        elif 种类=='list':
            if 'id' not in 选项 or 选项['id'] is None:
                raise 槽位错误(f'列表槽"{名称}"缺少 options.id')
            标识值=选项['id']
            for 已有条目 in 台账:
                已有形状=已有条目['options']
                if 'id' in 已有形状:
                    已有标识=已有形状['id']
                else:
                    已有标识=None
                if 已有标识==标识值 and 登记表工具.读取优先级(已有形状)==优先级:
                    raise 槽位错误(f'列表槽"{名称}"中 id 为"{标识值}"的条目已经有一条登记 {占用提示(已有条目)}')
        elif 种类=='chain':
            #链在绘制时用选择器选举，登记阶段不按格子判冲突
            if 'select' not in 选项 or 选项['select'] is None:
                raise 槽位错误(f'链槽"{名称}"缺少 options.select')
        if 'children' in 选项 and 选项['children'] is not None:
            子表=选项['children']
        else:
            子表=None
        自身.拒绝已被声明的子槽(子表)
        形状={}
        登记表工具.写入有值字段(选项,'key',形状)
        登记表工具.写入有值字段(选项,'id',形状)
        登记表工具.写入有值字段(选项,'order',形状)
        登记表工具.写入有值字段(选项,'label',形状)
        登记表工具.写入有值字段(选项,'priority',形状)
        条目={'component':组件,'options':形状}
        登记表工具.写入有值字段(选项,'select',条目)
        登记表工具.写入有值字段(选项,'inject',条目)
        if 子表 is not None:
            条目['children']=子表
        登记表工具.写入有值字段(选项,'registrant',条目)
        登记表工具.写入有值字段(选项,'存储',条目)
        下一批=台账+[条目]

        def 列表键(一条:dict)->tuple:
            '列表先按优先级，再按显示序'
            一条形状=一条['options']
            if 'order' in 一条形状 and 一条形状['order'] is not None:
                一条顺序=一条形状['order']
            else:
                一条顺序=0
            return (登记表工具.读取优先级(一条形状),一条顺序)

        def 优先级键(一条:dict)->object:
            '非列表只按优先级。同优先级保持登记先后，因为排序是稳定的'
            一条形状=一条['options']
            return 登记表工具.读取优先级(一条形状)

        if 种类=='list':
            下一批.sort(key=列表键)
        else:
            下一批.sort(key=优先级键)
        记录['entries']=tuple(下一批)
        自身.记下登记变更(名称,记录)
        自身.提交子槽声明(子表,f'槽"{名称}"里的一条{登记表工具.登记方后缀(选项)}',名称)

        def 拆除():
            '幂等。级联拆掉之后再调是空操作'
            仍在=False
            for 当前条目 in 记录['entries']:
                if 当前条目 is 条目:
                    仍在=True
                    break
            if not 仍在:
                return
            留下=[]
            for 当前条目 in 记录['entries']:
                if 当前条目 is not 条目:
                    留下.append(当前条目)
            记录['entries']=tuple(留下)
            自身.记下登记变更(名称,记录)
            自身.拆除条目(条目)
        return 拆除

    def 仍存活(自身,条目:dict)->bool:
        '这条登记是否还在任一槽的台账里'
        for 记录 in 自身.记录表.values():
            for 当前条目 in 记录['entries']:
                if 当前条目 is 条目:
                    return True
        return False

    def 取条目列表(自身,槽键:str)->tuple:
        '变更之间返回同一份台账'
        if 槽键 not in 自身.记录表:
            return 空条目
        return 自身.记录表[槽键]['entries']

    def 取槽位条目(自身,槽键:str)->list|tuple:
        '每格的遮蔽胜者。chain 不遮蔽，原样返回台账'
        if 槽键 not in 自身.记录表:
            return 空条目
        记录=自身.记录表[槽键]
        if 记录['spec'] is None:
            return 空条目
        种类=记录['spec']['kind']
        if 种类=='chain':
            return 记录['entries']
        胜者=[]
        已见格=set()
        for 当前条目 in 记录['entries']:
            形状=当前条目['options']
            if 种类=='keyed':
                if 'key' in 形状:
                    格子=形状['key']
                else:
                    格子=None
            elif 种类=='list':
                if 'id' in 形状:
                    格子=形状['id']
                else:
                    格子=None
            else:
                格子=None
            if 格子 in 已见格:
                continue
            已见格.add(格子)
            胜者.append(当前条目)
        return 胜者

    def 规格(自身,槽键:str)->dict|None:
        '已声明的运行时规格。未声明为 None'
        if 槽键 not in 自身.记录表:
            return None
        return 自身.记录表[槽键]['spec']

    def 声明世代(自身,槽键:str)->int:
        '声明寿命。增减条目不改变它，没声明过为 0'
        if 槽键 not in 自身.记录表:
            return 0
        return 自身.记录表[槽键]['declarationEpoch']

    def 订阅(自身,槽键:str,回调:可调用)->可调用:
        '订阅登记变更。微任务里合并通知，允许在声明前订阅'
        记录=自身.取记录(槽键)
        记录['listeners'].add(回调)

        def 退订():
            '之后的登记变更不再叫它'
            记录['listeners'].discard(回调)
        return 退订

    def 订阅声明(自身,槽键:str,回调:可调用)->可调用:
        '订阅声明和塌缩。同步通知，普通条目变更不通知'
        记录=自身.取记录(槽键)
        记录['declarationListeners'].add(回调)

        def 退订():
            '之后的声明和塌缩不再叫它'
            记录['declarationListeners'].discard(回调)
        return 退订

    def 版本(自身,槽键:str)->int:
        '单调版本。没碰过为 0'
        if 槽键 not in 自身.记录表:
            return 0
        return 自身.记录表[槽键]['version']

    def 变更时(自身,回调:可调用)->可调用:
        '每次变更同步通知，不合并'
        自身.变更监听.add(回调)

        def 退订():
            '之后的变更不再叫它'
            自身.变更监听.discard(回调)
        return 退订

    def 报告条目错误(自身,槽键:str,条目:dict,错误:object,信息:object):
        '通知崩溃，不写跨页标记'
        退出值=信息.get('abdicate') if isinstance(信息,dict) else None
        for 回调 in list(自身.条目错误监听):
            回调(槽键,条目,错误,{'abdicated':退出值})

    def 条目错误时(自身,回调:可调用)->可调用:
        '订阅条目和工厂崩溃。每次报告同步通知'
        自身.条目错误监听.add(回调)

        def 退订():
            '之后的崩溃报告不再叫它'
            自身.条目错误监听.discard(回调)
        return 退订

    def 拆除条目(自身,条目:dict):
        '塌缩条目声明的子槽'
        if 'children' in 条目:
            子表=条目['children']
        else:
            子表=None
        自身.拆除子槽(子表)

    def 拆除子槽(自身,子表:dict|None):
        '清掉子槽声明，并递归拆除子条目'
        if 子表 is None:
            return
        for 子键 in 子表.keys():
            if 子键 not in 自身.记录表:
                continue
            子记录=自身.记录表[子键]
            注定=list(子记录['entries'])
            子记录['spec']=None
            子记录['declaredBy']=None
            子记录['parent']=None
            子记录['declarationEpoch']=子记录['declarationEpoch']+1
            子记录['entries']=空条目
            自身.记下登记变更(子键,子记录)
            自身.通知声明(子记录)
            for 死条目 in 注定:
                自身.拆除条目(死条目)

    def 拒绝已被声明的子槽(自身,子表:dict|None):
        '一槽只能有一个声明者。没有子表则跳过'
        if 子表 is None:
            return
        for 子键 in 子表.keys():
            if 子键 not in 自身.记录表:
                continue
            子记录=自身.记录表[子键]
            if 子记录['spec'] is None:
                continue
            if 子记录['declaredBy'] is not None:
                声明者=子记录['declaredBy']
            else:
                声明者='未知条目'
            raise 槽位错误(f'槽"{子键}"已经被 {声明者} 声明过了')

    def 提交子槽声明(自身,子表:dict|None,声明者:str,父键:str):
        '整表写完再标变更，再同步通知。监听器可能立刻登记兄弟槽'
        if 子表 is None:
            return
        本批=[]
        for 子键,子规格 in 子表.items():
            子记录=自身.取记录(子键)
            子记录['spec']=子规格
            子记录['declaredBy']=声明者
            子记录['parent']=父键
            子记录['declarationEpoch']=子记录['declarationEpoch']+1
            本批.append((子键,子记录))
        for 一对 in 本批:
            自身.记下登记变更(一对[0],一对[1])
        for 一对 in 本批:
            自身.通知声明(一对[1])

    def 取记录(自身,槽键:str)->dict:
        '第一次碰到时创建空白记录，之后永不删除'
        if 槽键 in 自身.记录表:
            return 自身.记录表[槽键]
        记录={'spec':None,'declaredBy':None,'parent':None,'declarationEpoch':0,'entries':空条目,'version':0,'listeners':set(),'declarationListeners':set()}
        自身.记录表[槽键]=记录
        return 记录

    def 取工厂记录(自身,名称:str)->dict:
        '第一次碰到时创建空白工厂记录，之后永不删除'
        if 名称 in 自身.工厂表:
            return 自身.工厂表[名称]
        记录={'definition':None,'version':0,'listeners':set(),'occurrences':set()}
        自身.工厂表[名称]=记录
        return 记录

    def 排工厂定义通知(自身,记录:dict):
        '抬工厂版本。每次变更各排一次微任务，不与槽位登记通知合并'
        记录['version']=记录['version']+1

        def 稍后通知():
            '微任务里通知排程当时的工厂订阅者'
            for 回调 in list(记录['listeners']):
                回调()
        线程调度器.排微任务(稍后通知)

    def 记下登记变更(自身,槽键:str,记录:dict):
        '同步抬版本并通知变更监听。同一记录的订阅合并到一次微任务'
        记录['version']=记录['version']+1
        for 回调 in list(自身.变更监听):
            回调(槽键)
        自身.待通知记录[槽键]=记录
        if 自身.已排登记通知:
            return
        自身.已排登记通知=True

        def 稍后发出():
            '到点发出登记通知'
            自身.发出登记通知()
        线程调度器.排微任务(稍后发出)

    def 通知声明(自身,记录:dict):
        '同步通知声明寿命订阅者'
        for 回调 in list(记录['declarationListeners']):
            回调()

    def 发出登记通知(自身):
        '先复位排程标记，监听器里的变更可以重新排程'
        自身.已排登记通知=False
        待发=list(自身.待通知记录.values())
        自身.待通知记录.clear()
        for 待通知 in 待发:
            for 回调 in list(待通知['listeners']):
                回调()
