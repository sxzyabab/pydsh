'原生 v4 元数据与当前格式自有关系校验'
from __future__ import annotations
lazy from os.path import isabs as 是否绝对路径#cwd须为绝对路径
lazy from ...基础设施.通用工具 import 紧凑json编码#未知类型诊断
lazy from .异常 import 会话格式错误,会话格式不支持迁移错误
lazy from .json import 会话格式json工具
lazy from .消息结构.开发者 import 开发者消息校验
lazy from .消息结构.工具角色 import 工具角色校验
lazy from .消息结构.已退役语法 import 已退役语法校验
lazy from .消息结构.系统消息 import 系统消息校验
lazy from .消息结构.消息源列表 import 消息来源校验
lazy from .关系.关系 import 断言v4生命周期关系
lazy from .关系.分叉结果 import 分叉结果工具

__all__=[
    '已发布v4头校验','已发布v4产物校验',
]

class 已发布v4头校验:
    '原生 v4 逻辑会话头的字段与形状'
    必填=('version','id','createdAt','isSeeded','delegationDepth')
    可选=('cwd','parentSession','origin','agentPreset')

    @staticmethod
    def 断言(会话头:object):
        '校验精确的原生 V4 逻辑会话头'
        #先确认是 v4 对象，再查缺键和意外键
        if not 会话格式json工具.是否会话格式json对象(会话头) or 会话头.get('version')!=4:
            raise 会话格式错误('需要 format v4 头')
        允许=set(已发布v4头校验.必填)|set(已发布v4头校验.可选)
        缺=None
        for 键名 in 已发布v4头校验.必填:
            if 键名 not in 会话头:
                缺=键名
                break
        意外=None
        for 键名 in 会话头.keys():
            if 键名 not in 允许:
                意外=键名
                break
        if 缺 is not None:
            raise 会话格式错误('format v4 头缺少必填字段 '+缺)
        if 意外 is not None:
            raise 会话格式错误('format v4 头含有意外字段 '+意外)

        #id、创建时间、委派深度和 isSeeded 按字段校验
        if not isinstance(会话头.get('id'),str):
            raise 会话格式错误('format v4 头的 id 必须是字符串')
        会话格式json工具.会话格式计数(会话头['createdAt'],'format v4 header createdAt')
        会话格式json工具.会话格式计数(会话头['delegationDepth'],'format v4 header delegationDepth')
        if not isinstance(会话头.get('isSeeded'),bool):
            raise 会话格式错误('format v4 头的 isSeeded 必须是布尔')

        #cwd 必须是绝对路径；origin 只能是 subagent
        if 'cwd' in 会话头 and (not isinstance(会话头['cwd'],str) or not 是否绝对路径(会话头['cwd'])):
            raise 会话格式错误('format v4 头的 cwd 必须是绝对路径')
        for 键名 in ('parentSession','agentPreset'):
            if 键名 in 会话头 and not isinstance(会话头[键名],str):
                raise 会话格式错误('format v4 头的 '+键名+' 必须是字符串')
        if 'origin' in 会话头 and 会话头['origin']!='subagent':
            raise 会话格式错误('format v4 头的 origin 必须是 "subagent"')

class 名录事实校验:
    'subagent/catalog 载荷上受支持的带版本字段'
    模式集合=('continuable','one-shot','external','unknown')
    版本集合=(0,1,2)

    @staticmethod
    def 校验(待验值:object,主语:str='subagent/catalog')->dict:
        '校验名录成员所用的版本化字段，不解释扩展'
        if not 会话格式json工具.是否会话格式json对象(待验值):
            raise 会话格式错误(主语+' 需要受支持的带版本目录事实')
        版本=待验值.get('version')
        模式=待验值.get('mode')
        if (版本 not in 名录事实校验.版本集合
            or not isinstance(待验值.get('childId'),str)
            or 模式 not in 名录事实校验.模式集合
            or ((版本==2)!=(模式=='external'))#版本 2 当且仅当外部模式
            or (版本==0 and 模式=='unknown')
            or (模式=='continuable' and not isinstance(待验值.get('label'),str))
            or ('label' in 待验值 and not isinstance(待验值['label'],str))):
            raise 会话格式错误(主语+' 需要受支持的带版本目录事实')
        会话格式json工具.会话格式计数(待验值['childCreatedAt'],'目录子项创建时间')
        return 待验值

class 已发布v4产物校验:
    '原生 V4 产物的继承切口、词表、消息准入与关系归属'
    投递事件类型='session-log-deepseek/delivery-accepted'

    @staticmethod
    def 恢复(产物:dict,已知事件类型:object)->dict:
        '校验 V4 继承、词表、原生消息准入与生命周期归属'
        #头和继承切口先拒绝越界；未播种却带继承也拒绝
        已发布v4头校验.断言(产物['header'])
        切割=会话格式json工具.会话格式计数(产物['inheritedEventCount'],'format v4 继承事件数')
        if 切割>len(产物['events']):
            raise 会话格式错误('format v4 的继承事件数超过了它的事件')
        if (not 产物['header']['isSeeded']) and 切割!=0:
            raise 会话格式错误('未播种的 format v4 Session 含有继承事件')

        #逐事件核对词表和稠密序号；未知但可忽略的跳过载荷
        末次继承标记=None
        for 下标,事件 in enumerate(产物['events']):
            if 事件['type'] not in 已知事件类型 and 事件.get('ignorable') is not True:
                raise 会话格式不支持迁移错误(
                    f'format v4 含有未知事件类型 {紧凑json编码(事件["type"])}，位于 seq {下标}',
                )
            if 事件['seq']!=下标:
                raise 会话格式错误(f'format v4 事件 {下标} 不是稠密序号')
            if 事件['type'] not in 已知事件类型:
                continue
            已退役语法校验.断言(事件)
            系统消息校验.断言(事件)
            工具角色校验.断言(事件)
            分叉结果工具.断言v4分叉结果(事件)
            if (事件['type']=='session/end-seed' and 会话格式json工具.是否会话格式json对象(事件['data'])
                and 事件['data'].get('inherited') is True):
                末次继承标记=下标

        #播种标记必须落在切口上，然后再查关系
        if 产物['header']['isSeeded'] and 末次继承标记!=切割:
            raise 会话格式错误('format v4 播种头与它最后继承的 end-seed 标记不一致')
        if (not 产物['header']['isSeeded']) and 末次继承标记 is not None:
            raise 会话格式错误('format v4 未播种 Session 含有继承的 end-seed 标记')
        已发布v4产物校验.断言关系(产物,已知事件类型)
        return 产物

    @staticmethod
    def 断言关系(产物:dict,已知事件类型:object):
        '校验原生开发者字段、消息来源、生命周期、名录与投递关系'
        标识集=set()
        for 事件 in 产物['events']:
            if 事件['type'] not in 已知事件类型:
                continue
            开发者消息校验.断言(事件)
            消息来源校验.断言(事件)
            投递标识=已发布v4产物校验.校验投递已接受(事件,4)
            if (投递标识 is not None
                and not ('parentSession' in 产物['header'] and 事件['seq']<产物['inheritedEventCount'])
                and 投递标识!=产物['header']['id']):
                raise 会话格式错误('当代 delivery 标记指向了错误的 Session')
            if 事件['type']=='subagent/catalog' and 事件['seq']>=产物['inheritedEventCount']:
                事实=名录事实校验.校验(事件['data'])
                标识=事实['childId']
                if 标识 in 标识集:
                    raise 会话格式错误('重复的目录子项 '+标识)
                标识集.add(标识)
        断言v4生命周期关系(产物,已知事件类型)

    @staticmethod
    def 校验投递已接受(事件:dict,当前版本:int)->str|None:
        '在评估归属前校验投递代次与活动代次坐标；不是投递事件时交回 None'
        if 事件['type']!=已发布v4产物校验.投递事件类型:
            return None
        数据=事件['data']
        if not 会话格式json工具.是否会话格式json对象(数据):
            raise 会话格式错误('delivery-accepted 的 data 必须是对象')
        版本=会话格式json工具.会话格式计数(0 if 'sessionFormatVersion' not in 数据 else 数据['sessionFormatVersion'],'delivery sessionFormatVersion')
        if 版本!=当前版本:
            return None
        直至序号=会话格式json工具.会话格式计数(数据['throughSeq'],'delivery throughSeq')
        if 直至序号>=事件['seq']:
            raise 会话格式错误('delivery 的 throughSeq 必须早于它的标记')
        标识=数据.get('sessionId')
        if not isinstance(标识,str) or len(标识)==0:
            raise 会话格式错误('delivery 需要非空的 Session id')
        return 标识
