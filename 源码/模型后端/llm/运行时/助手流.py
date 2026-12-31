'一次模型流尝试的无损紧凑表示'
from __future__ import annotations
lazy import re#非空白检测
lazy from collections.abc import Callable as 可调用
lazy from ....基础设施.通用工具 import 重载运算符
lazy from ..契约.消息 import 消息工具
lazy from .助手流校验 import 助手流校验工具
lazy from .组装器 import 块组装器

__all__=(#仅中文公开名
    '助手流累积器',
    '助手流工具',
)

非空白=re.compile(r'\S')

class 助手流工具:
    '紧凑助手流记录上的纯查询、展开与组装操作'
    @staticmethod
    def 含非空白(文本:str)->bool:
        '文本是否含非空白字符'
        return 非空白.search(文本) is not None

    @staticmethod
    def 块对读者可见(块:dict)->bool:
        '完成内容块是否对 transcript 读者可见'
        if 块['type']=='tool-call':
            return False
        if 块['type']=='text' or 块['type']=='reasoning':
            return 助手流工具.含非空白(块['text'])
        return True

    @staticmethod
    def 是否令牌增量(块:dict)->bool:
        '一块是否携带模型首枚输出令牌，供延迟测量'
        return 消息工具.是否词增量(块)

    @staticmethod
    def 是否可见块(块:dict)->bool:
        '单块本身是否贡献读者可见的 transcript 内容'
        类型=块['type']
        if 类型=='text-delta' or 类型=='reasoning-delta':
            return 助手流工具.含非空白(块['text'])
        if 类型=='block-start':
            return 块['blockType']!='text' and 块['blockType']!='reasoning' and 块['blockType']!='tool-call'
        if 类型=='block-end':
            return 助手流工具.块对读者可见(块['block'])
        return False

    @staticmethod
    def 块是否含可见文本(块:dict)->bool:
        '一块是否携带非空白文本，作为文本增量或完成的文本块'
        if 块['type']=='text-delta':
            return 助手流工具.含非空白(块['text'])
        return 块['type']=='block-end' and 块['block']['type']=='text' and 助手流工具.含非空白(块['block']['text'])

    @staticmethod
    def 片段非空(片段:str)->bool:
        '打包游程成员片段是否非空'
        return 片段!=''

    @staticmethod
    def 游程首匹配成员时间(游程:dict,谓词:可调用)->int|None:
        '扫描打包游程，返回首个谓词为真的成员时间'
        片段=游程['args'] if 游程['type']=='tool-call-chunks' else 游程['texts']
        时间=游程['time0']
        for 下标 in range(len(片段)):
            if 下标>0:
                时间=时间+游程['dt'][下标-1]
            if 谓词(片段[下标]):
                return 时间
        return None

    @staticmethod
    def 游程首令牌时间(游程:dict)->int|None:
        '一条打包游程中 isTokenDelta 接受的首个成员的时间'
        if 游程['type']=='tool-call-chunks' and 'name' in 游程:
            return 游程['time0']#带名字从首成员起算
        return 助手流工具.游程首匹配成员时间(游程,助手流工具.片段非空)

    @staticmethod
    def 游程首可见时间(游程:dict)->int|None:
        '一条打包游程中 isVisibleChunk 接受的首个成员的时间'
        if 游程['type']=='tool-call-chunks':
            return None
        return 助手流工具.游程首匹配成员时间(游程,助手流工具.含非空白)

    @staticmethod
    def 助手流首令牌时间(流:list)->int|None:
        '一条紧凑流中按是否令牌增量计的首枚令牌时间'
        for 记录 in 流:
            if 记录['type']=='chunk':
                时间=记录['time'] if 助手流工具.是否令牌增量(记录['chunk']) else None
            else:
                时间=助手流工具.游程首令牌时间(记录)
            if 时间 is not None:
                return 时间
        return None

    @staticmethod
    def 助手流是否有可见内容(流:list)->bool:
        '一条紧凑流是否按是否可见块携带任何读者可见内容'
        for 记录 in 流:
            if 记录['type']=='chunk':
                if 助手流工具.是否可见块(记录['chunk']):
                    return True
            elif 助手流工具.游程首可见时间(记录) is not None:
                return True
        return False

    @staticmethod
    def 助手流是否有可见文本(流:list)->bool:
        '一条紧凑流是否按块是否含可见文本携带非空白文本'
        for 记录 in 流:
            if 记录['type']=='text-chunks':
                for 文本 in 记录['texts']:
                    if 助手流工具.含非空白(文本):
                        return True
            elif 记录['type']=='chunk' and 助手流工具.块是否含可见文本(记录['chunk']):
                return True
        return False

    @staticmethod
    def 末条助手流块(流:list,类型:str)->dict|None:
        '一种从不打包的原始块类型的最后一块，自后向前扫描'
        for 下标 in range(len(流)-1,-1,-1):
            记录=流[下标]
            if 记录['type']=='chunk' and 记录['chunk']['type']==类型:
                return 记录['chunk']
        return None

    @staticmethod
    def 助手流块列表(流:list,类型:str)->list:
        '一种从不打包的原始块类型的全部块，按流顺序'
        块列表=[]
        for 记录 in 流:
            if 记录['type']=='chunk' and 记录['chunk']['type']==类型:
                块列表.append(记录['chunk'])
        return 块列表

    @staticmethod
    def 拼接助手流文本(流:list)->str:
        '按流顺序拼接的全部 text-delta 片段；排除推理与工具调用片段'
        片段=[]
        for 记录 in 流:
            if 记录['type']=='text-chunks':
                片段.append(''.join(记录['texts']))
            elif 记录['type']=='chunk' and 记录['chunk']['type']=='text-delta':
                片段.append(记录['chunk']['text'])
        return ''.join(片段)

    @staticmethod
    def 展开助手流(流:list)->list:
        '把一次持久助手结算的紧凑记录展开为精确带时块序列，保留每个原始增量边界；记录或重建时间戳非法时抛 TypeError'
        块列表=[]
        for 候选 in 流:
            记录=助手流校验工具.校验记录(候选)
            if 记录['type']=='chunk':
                块列表.append({'time':记录['time'],'chunk':记录['chunk']})
                continue
            成员=记录['args'] if 记录['type']=='tool-call-chunks' else 记录['texts']
            时间=记录['time0']
            for 下标 in range(len(成员)):
                if 下标>0:
                    时间=时间+记录['dt'][下标-1]
                if 记录['type']=='text-chunks':
                    块={'type':'text-delta','index':记录['index'],'text':成员[下标]}
                elif 记录['type']=='reasoning-chunks':
                    块={'type':'reasoning-delta','index':记录['index'],'text':成员[下标]}
                else:
                    块={
                        'type':'tool-call-delta',
                        'index':记录['index'],
                        'id':记录['id'],
                        'argumentsDelta':成员[下标],
                    }
                    if 'name' in 记录:
                        块['name']=记录['name']
                块列表.append({'time':时间,'chunk':块})
        return 块列表

    @staticmethod
    def 组装助手流(流:list,组装器:块组装器|None=None)->块组装器:
        """把一条紧凑流喂入块组装器而不物化成员。

        每条游程贡献一个携带其拼接片段的增量；原始块按记录推入。记录被信任、不校验：
        在耐久边界读到的流请先用展开助手流校验
        """
        if 组装器 is None:
            组装器=块组装器()
        for 记录 in 流:
            类型=记录['type']
            if 类型=='chunk':
                组装器 << 记录['chunk']
            elif 类型=='text-chunks':
                组装器 << {'type':'text-delta','index':记录['index'],'text':''.join(记录['texts'])}
            elif 类型=='reasoning-chunks':
                组装器 << {'type':'reasoning-delta','index':记录['index'],'text':''.join(记录['texts'])}
            elif 类型=='tool-call-chunks':
                块={
                    'type':'tool-call-delta',
                    'index':记录['index'],
                    'id':记录['id'],
                    'argumentsDelta':''.join(记录['args']),
                }
                if 'name' in 记录 and 记录['name'] is not None:
                    块['name']=记录['name']
                组装器 << 块
            else:
                raise ValueError('助手流记录类型不认识：'+repr(记录))
        return 组装器

class 助手流累积器:
    '增量压缩一次尝试，不另保留一份原始块列表'
    def __init__(自身):
        '初始化空记录'
        自身._记录列表=[]

    @重载运算符('<<')
    def 推入(自身,值:dict)->dict:
        '向紧凑尝试流添加一块带时块；值含 time 与 chunk，返回供组装与实时发布用的拆离不可变副本'
        时间=助手流校验工具.校验整数时间(值['time'])
        块=助手流校验工具.快照块(值['chunk'])
        带时={'time':时间,'chunk':块}
        前=自身._记录列表[-1] if 自身._记录列表 else None
        类型=块['type']
        #文本和推理：同一下标且时间差可逆才并进游程
        match 类型:
            case 'text-delta' | 'reasoning-delta':
                助手流校验工具.校验非负整数下标(块['index'],类型)
                if not isinstance(块.get('text'),str):
                    raise TypeError(类型+' 的 text 必须是字符串')
                记录类型='text-chunks' if 类型=='text-delta' else 'reasoning-chunks'
                间隙=助手流校验工具.计算整数间隙(前['lastTime'],时间) if 前 is not None and 前['type']==记录类型 else None
                if (前 is not None and 前['type']==记录类型 and 前['index']==块['index'] and 间隙 is not None):
                    前['dt'].append(间隙)
                    前['texts'].append(块['text'])
                    前['lastTime']=时间
                else:
                    自身._记录列表.append({
                        'type':记录类型,
                        'time0':时间,
                        'index':块['index'],
                        'dt':[],
                        'texts':[块['text']],
                        'lastTime':时间,
                    })
            #空 id 或空名退回原始块；同下标、同 id、同名且时间差可逆才合并
            case 'tool-call-delta':
                助手流校验工具.校验非负整数下标(块['index'],类型)
                if not isinstance(块.get('id'),str):
                    raise TypeError('tool-call-delta 的 id 必须是字符串')
                if 'name' in 块 and not isinstance(块['name'],str):
                    raise TypeError('tool-call-delta 的 name 必须是字符串')
                if not isinstance(块.get('argumentsDelta'),str):
                    raise TypeError('tool-call-delta 的 argumentsDelta 必须是字符串')
                if len(块['id'])==0 or 块.get('name')=='':
                    自身._记录列表.append({'type':'chunk','time':时间,'chunk':块})
                else:
                    间隙=助手流校验工具.计算整数间隙(前['lastTime'],时间) if 前 is not None and 前['type']=='tool-call-chunks' else None
                    同名=(前 is not None and 前['type']=='tool-call-chunks'
                        and (('name' in 前)==('name' in 块))
                        and 前.get('name')==块.get('name'))#有没有 name 必须一致
                    if (前 is not None and 前['type']=='tool-call-chunks'
                        and 前['index']==块['index'] and 前['id']==块['id']
                        and 同名 and 间隙 is not None):
                        前['dt'].append(间隙)
                        前['args'].append(块['argumentsDelta'])
                        前['lastTime']=时间
                    else:
                        记录={
                            'type':'tool-call-chunks',
                            'time0':时间,
                            'index':块['index'],
                            'dt':[],
                            'id':块['id'],
                            'args':[块['argumentsDelta']],
                            'lastTime':时间,
                        }
                        if 'name' in 块:
                            记录['name']=块['name']
                        自身._记录列表.append(记录)
            #开始、结束、用量和终止都不打包
            case 'block-start' | 'block-end' | 'usage' | 'finish':
                自身._记录列表.append({'type':'chunk','time':时间,'chunk':块})
            case _:
                raise ValueError('助手流块类型不认识：'+repr(块))
        return 带时

    def 快照(自身)->list:
        '返回当前紧凑尝试流'
        输出=[]
        for 记录 in 自身._记录列表:
            if 记录['type']=='chunk':
                输出.append(dict(记录))
                continue
            耐久={字段名:字段值 for 字段名,字段值 in 记录.items() if 字段名!='lastTime'}#去掉运行时末时
            if 耐久['type']=='tool-call-chunks':
                输出.append({**耐久,'dt':list(耐久['dt']),'args':list(耐久['args'])})
            else:
                输出.append({**耐久,'dt':list(耐久['dt']),'texts':list(耐久['texts'])})
        return 输出
