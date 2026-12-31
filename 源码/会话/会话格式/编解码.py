'当前 v4 物理 JSON 编解码器与行准入'
from __future__ import annotations
lazy from .json import 会话格式json工具
lazy from .异常 import 会话格式错误
lazy from .校验 import 已发布v4头校验
lazy from .消息结构.开发者 import 开发者消息校验
lazy from .消息结构.已退役语法 import 已退役语法校验
lazy from .消息结构.系统消息 import 系统消息校验
lazy from .消息结构.工具角色 import 工具角色校验
lazy from .消息结构.消息源列表 import 消息来源校验
lazy from .关系.分叉结果 import 分叉结果工具

__all__=[#仅中文公开名
    '会话格式编解码工具','已发布v4会话格式编解码器',
]

头必填=('type','version','id','createdAt','isSeeded','delegationDepth')
头可选=('cwd','parentSession','origin','agentPreset')
事件必填=('type','seq','time','data')
事件可选=('ignorable','sourceEventSeqs','surfaceOp')

class 会话格式编解码工具:
    '围绕当前 v4 物理行准入的操作'

    @staticmethod
    def 断言v4行准入(行:object,已知事件类型:object=None):
        '在扫描器丢弃可恢复尾部之前应用原生 V4 准入'
        if 会话格式json工具.是否会话格式json对象(行):
            if (行.get('type')=='developer/message' and 行.get('ignorable') is True
                and (已知事件类型 is None or 'developer/message' not in 已知事件类型)):#物理解码推迟可忽略开发者
                return
            开发者消息校验.断言(行)
        消息来源校验.断言源行准入(行)
        已退役语法校验.断言(行)
        系统消息校验.断言(行)
        if not 会话格式json工具.是否会话格式json对象(行) or 行.get('type')!='tool/result':
            return
        工具角色校验.断言(行)
        分叉结果工具.断言v4分叉结果(行)

class 事件出处工具:
    '物理行 sourceEventSeqs 的单点与范围混排表示'

    @staticmethod
    def 展开(待验值:object,最大条目:int)->list:
        '把单点与 [start,end] 范围展开为唯一更早序号'
        if not isinstance(待验值,list):
            raise 会话格式错误('sourceEventSeqs 必须是数组')
        输出=[]
        有范围=False
        for 项 in 待验值:
            if not isinstance(项,list):
                输出.append(会话格式json工具.会话格式计数(项,'sourceEventSeqs 的成员'))
                continue
            if len(项)!=2:
                raise 会话格式错误('sourceEventSeqs 范围必须是 [start, end] 二元组')
            起点=会话格式json工具.会话格式计数(项[0],'sourceEventSeqs 范围起点')
            终点=会话格式json工具.会话格式计数(项[1],'sourceEventSeqs 范围终点')
            if 起点>终点 or 终点>=最大条目 or 终点-起点+1>最大条目-len(输出):
                raise 会话格式错误('sourceEventSeqs 范围超出其事件 seq')
            for 序号 in range(起点,终点+1):
                输出.append(序号)
            有范围=True

        #展开后必须互不相同且都早于本行；带范围时还须严格递增
        见过序号=set()
        for 序号值 in 输出:
            if 序号值>=最大条目 or 序号值 in 见过序号:
                raise 会话格式错误('sourceEventSeqs 范围必须包含互不相同的更早 seq')
            见过序号.add(序号值)
        if 有范围:
            for 下标 in range(1,len(输出)):
                if 输出[下标]<=输出[下标-1]:
                    raise 会话格式错误('sourceEventSeqs 范围必须严格递增')
        return 输出

    @staticmethod
    def 压缩(序号列表:list)->list:
        '把严格递增序号压缩为单点与长度≥3 的范围'
        for 下标 in range(1,len(序号列表)):
            if 序号列表[下标]<=序号列表[下标-1]:
                return list(序号列表)
        输出=[]
        下标=0
        while 下标<len(序号列表):
            起点=序号列表[下标]
            终点=起点
            while 下标+1<len(序号列表) and 序号列表[下标+1]==终点+1:
                下标+=1
                终点+=1
            if 终点-起点>=2:
                输出.append([起点,终点])
            else:
                输出.append(起点)
                if 终点-起点==1:#相邻两点
                    输出.append(终点)
            下标+=1
        return 输出

class 已发布v4会话格式编解码器类型:
    '当前 v4 物理 JSON 编解码器'
    版本=4

    @staticmethod
    def 物理记录(待验值:object,标签:str)->dict:
        '要求值为非 null 非数组对象'
        if not isinstance(待验值,dict):
            raise 会话格式错误(f'{标签} 必须是对象')
        return 待验值

    @staticmethod
    def 解码物理头(待验值:object)->dict:
        '解码头为逻辑 v4 元数据'
        快照=会话格式json工具.快照会话格式json(待验值,'format v4 物理头')
        记录=已发布v4会话格式编解码器类型.物理记录(快照,'format v4 物理头')
        会话格式json工具.要求精确键(记录,头必填,头可选,'format v4 物理头')
        if 记录['type']!='session' or 记录['version']!=4:
            raise 会话格式错误('需要 format v4 物理会话头')
        if not isinstance(记录['id'],str):
            raise 会话格式错误('format v4 头的 id 必须是字符串')
        创建时间=会话格式json工具.会话格式计数(记录['createdAt'],'format v4 头的 createdAt')
        委托深度=会话格式json工具.会话格式计数(记录['delegationDepth'],'format v4 头的 delegationDepth')
        if not isinstance(记录['isSeeded'],bool):
            raise 会话格式错误('format v4 头的 isSeeded 必须是布尔')
        for 键名 in ('cwd','parentSession','agentPreset'):
            if 键名 in 记录 and not isinstance(记录[键名],str):
                raise 会话格式错误(f'format v4 头的 {键名} 必须是字符串')
        if 'origin' in 记录 and 记录['origin']!='subagent':
            raise 会话格式错误('format v4 头的 origin 必须是 "subagent"')

        #逻辑头只带已出现的可选字段，缺席不补 null
        逻辑头={'version':4,'id':记录['id'],'createdAt':创建时间,'isSeeded':记录['isSeeded'],'delegationDepth':委托深度}
        for 键名 in ('cwd','parentSession','origin','agentPreset'):
            if 键名 in 记录:
                逻辑头[键名]=记录[键名]
        已发布v4头校验.断言(逻辑头)
        return 会话格式json工具.快照会话格式json(逻辑头,'format v4 逻辑头')

    @staticmethod
    def 解码事件行(待验值:object,行下标:int)->dict:
        '解码一行物理事件，压缩出处时展开'
        记录=已发布v4会话格式编解码器类型.物理记录(待验值,f'format v4 第 {行下标} 行')
        会话格式json工具.要求精确键(记录,事件必填,事件可选,f'format v4 第 {行下标} 行')
        if not isinstance(记录['type'],str):
            raise 会话格式错误(f'format v4 第 {行下标} 行的 type 必须是字符串')
        会话格式json工具.会话格式整数(记录['time'],f'format v4 第 {行下标} 行的 time')
        if 'ignorable' in 记录 and 记录['ignorable'] is not True:
            raise 会话格式错误(f'format v4 第 {行下标} 行的 ignorable 若出现则必须为 true')
        if 'sourceEventSeqs' not in 记录:
            return 记录
        序号=会话格式json工具.会话格式计数(记录['seq'],f'format v4 第 {行下标} 行的 seq')
        带出处=dict(记录)
        带出处['sourceEventSeqs']=事件出处工具.展开(记录['sourceEventSeqs'],序号)
        return 带出处

    @staticmethod
    def 编码物理头(会话头:dict,继承事件数:int)->dict:
        '编码 v4 物理头记录'
        已发布v4头校验.断言(会话头)
        切割=会话格式json工具.会话格式计数(继承事件数,'format v4 继承事件数')
        if not 会话头['isSeeded'] and 切割!=0:
            raise 会话格式错误('未播种的 format v4 Session 含有继承事件')
        物理头={'type':'session','version':4,'id':会话头['id'],'createdAt':会话头['createdAt'],'isSeeded':会话头['isSeeded'],'delegationDepth':会话头['delegationDepth']}
        for 键名 in ('cwd','parentSession','origin','agentPreset'):
            if 键名 in 会话头:
                物理头[键名]=会话头[键名]
        return 物理头

    def 解码头(自身,待验值:object)->dict:
        '把物理头解码为逻辑 v4 元数据'
        return 已发布v4会话格式编解码器类型.解码物理头(待验值)

    def 建解码器(自身,头值:object,恢复:str)->_当前解码器:
        '以显式失败策略创建逐行解码器'
        return _当前解码器(头值,恢复)

    def 编码头(自身,会话头:dict,继承事件数:int)->dict:
        '编码当代物理头记录'
        return 已发布v4会话格式编解码器类型.编码物理头(会话头,继承事件数)

    def 编码事件(自身,事件:dict)->dict:
        '把一条逻辑事件编码为物理记录'
        if 事件['type']=='developer/message' and 事件.get('ignorable') is True:
            开发者消息校验.断言(事件)
            已退役语法校验.断言(事件)
        会话格式编解码工具.断言v4行准入(事件)
        if 'sourceEventSeqs' not in 事件:
            return 事件
        带压缩=dict(事件)
        带压缩['sourceEventSeqs']=事件出处工具.压缩(事件['sourceEventSeqs'])
        return 会话格式json工具.快照会话格式json(带压缩,f"format v4 事件 {事件['seq']} 的出处")

class _当前解码器:
    '以显式失败策略逐行解码 v4'
    头继承事件数=None#v4 的继承切口要到行读完才知道，创建时没有

    def __init__(自身,头值:object,恢复:str):
        '解码头并初始化行状态'
        自身.头=已发布v4会话格式编解码器类型.解码物理头(头值)
        自身._恢复=恢复
        自身._行下标=0
        自身._事件数=0
        自身._发现继承切口=None
        自身._问题=None

    def 解码行(自身,待验值:object,上下文:object):
        '行准入后解码一行并同步发出事件'
        #行号先前进；准入失败不进入可恢复路径
        当前行=自身._行下标
        自身._行下标+=1
        会话格式编解码工具.断言v4行准入(待验值)

        #可恢复模式只记首个错误，遇到 turn/end 再抛出
        try:
            事件=已发布v4会话格式编解码器类型.解码事件行(待验值,当前行)
        except (KeyError,TypeError,ValueError,AttributeError) as 错误:#行里的字段形态不对时由取值本身报错
            问题=会话格式错误(f'format v4 第 {当前行} 行格式非法',错误)
            if 自身._恢复=='strict':
                raise 问题
            if 自身._问题 is None:
                自身._问题=问题
            return
        except 会话格式错误 as 错误:
            if 自身._恢复=='strict':
                raise
            if 自身._问题 is None:
                自身._问题=错误
            return
        if 自身._问题 is not None:
            if 事件['type']=='turn/end':
                raise 自身._问题
            return

        #序号必须接上已接受事件；结束种子记下继承切口
        if 事件['seq']!=自身._事件数:
            间隙=会话格式错误(
                f'format v4 第 {当前行} 行的 seq 有缺口（期望 {自身._事件数}，实际 {事件["seq"]}）',
            )
            if 自身._恢复=='strict':
                raise 间隙
            自身._问题=间隙
            if 事件['type']=='turn/end':
                raise 自身._问题
            return
        自身._事件数+=1
        if 事件['type']=='session/end-seed':
            数据=已发布v4会话格式编解码器类型.物理记录(事件['data'],f"session/end-seed {事件['seq']} 的 data")
            if 数据.get('inherited') is True:
                自身._发现继承切口=事件['seq']
        上下文.发出事件(事件)

    def 完成(自身,_上下文:object)->int:
        '完成行校验并返回精确继承切口'
        if 自身.头['isSeeded'] and 自身._发现继承切口 is None:
            raise 会话格式错误('format v4 已播种 Session 缺少继承的 end-seed 标记')
        if (not 自身.头['isSeeded']) and 自身._发现继承切口 is not None:
            raise 会话格式错误('format v4 未播种 Session 含有继承的 end-seed 标记')
        return 0 if 自身._发现继承切口 is None else 自身._发现继承切口

已发布v4会话格式编解码器=已发布v4会话格式编解码器类型()
