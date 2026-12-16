'市场索引的版本规则：SemVer 区间、预发布键、版本序与版本表'
import math
import re#模块层编译一次
from .读取与校验.字段 import 失败,获取对象,获取字符串,可选,未提供
from .网址 import 读来源

__all__=()

#式子按 SemVer 2.0.0 与 node 的范围写法：数字段无前导零，比较符、波浪、插入和连字符范围分开认
数字='(?:0|[1-9]\\d*)'
预发布段=f'(?:{数字}|\\d*[a-zA-Z-][0-9a-zA-Z-]*)'
语义版本=re.compile(
    f'^{数字}\\.{数字}\\.{数字}(?:-{预发布段}(?:\\.{预发布段})*)?(?:\\+[0-9a-zA-Z-]+(?:\\.[0-9a-zA-Z-]+)*)?\\Z',
    re.ASCII,
)
最大发布时间戳=10**11#发布秒须小于 10^11
比较运算符=re.compile(r'^(?:<=|>=|<|>|=)\s*',re.ASCII)
部分版本=re.compile(
    r'v?(?:(?:0|[1-9]\d*)|[xX*])(?:\.(?:(?:0|[1-9]\d*)|[xX*])){0,2}'
    r'(?:-(?:(?:0|[1-9]\d*)|\d*[a-zA-Z-][0-9a-zA-Z-]*)(?:\.(?:(?:0|[1-9]\d*)|\d*[a-zA-Z-][0-9a-zA-Z-]*))*)?'
    r'(?:\+[0-9a-zA-Z-]+(?:\.[0-9a-zA-Z-]+)*)?',
    re.ASCII,
)
连字符范围=re.compile(r'\s+-\s+',re.ASCII)

def 是语义版本范围(文本):
    '文本是否是 SemVer 范围。空串表示任意版本；坏的比较器拒绝'
    文本=文本.strip()
    if 文本=='':
        return True
    for 或组 in 文本.split('||'):
        if not 解析与组(或组):
            return False
    return True

def 解析与组(文本):
    '解析一组用空白隔开的比较器，含波浪、插入和连字符范围'
    剩余=文本.strip()
    if 剩余=='':
        return False
    while 剩余!='':
        #以比较符开头时，运算符和版本必须成对，否则整组拒绝
        if 剩余[0] in '<>=':
            匹配=比较运算符.match(剩余)
            if 匹配 is None:
                return False
            剩余=剩余[匹配.end():]
            版本=部分版本.match(剩余)
            if 版本 is None:
                return False
            剩余=剩余[版本.end():].strip()
            continue

        #~> 与 ~^ 只剥标记，版本留到这一轮末尾认
        if 剩余.startswith('~>'):
            剩余=剩余[2:].lstrip()
        elif 剩余[0] in '~^':
            剩余=剩余[1:].lstrip()
        else:
            #连字符范围要左右都是版本；版本后紧贴非空白则拒绝
            版本=部分版本.match(剩余)
            if 版本 is None:
                return False
            之后=剩余[版本.end():]
            连=连字符范围.match(之后)
            if 连 is not None:
                右=部分版本.match(之后[连.end():])
                if 右 is None:
                    return False
                剩余=之后[连.end()+右.end():].strip()
                continue
            if 之后!='' and not 之后[0].isspace():
                return False
            剩余=之后.strip()
            continue
        版本=部分版本.match(剩余)
        if 版本 is None:
            return False
        剩余=剩余[版本.end():].strip()
    return True

#抛出的原因串保持格式笔记里的英文，调用方按原文比对
def 读引擎(值,路径):
    '读运行时要求。只保留 dsh，且不能是 workspace: 范围'
    对象=获取对象(值,路径)

    def 读范围(成员,位于):
        '读 SemVer 范围，拒绝 workspace:'
        范围=获取字符串(成员,位于)
        if 范围.startswith('workspace:'):
            失败(位于,'must not be a workspace: range')
        if not 是语义版本范围(范围):
            失败(位于,'must be a SemVer range')
        return 范围

    范围=可选(对象,'dsh',路径,读范围)
    if 范围 is 未提供:
        return {}
    return {'dsh':范围}

def 是整数秒(值):
    '是非布尔的整数。整值浮点收成 int'
    if isinstance(值,bool):
        return None
    if isinstance(值,int):
        return 值
    if isinstance(值,float) and math.isfinite(值) and 值.is_integer():
        return int(值)
    return None

def 读市场版本(值,路径):
    '读一个精确版本：SemVer、Unix 秒、来源和引擎'
    对象=获取对象(值,路径)
    版本=获取字符串(对象['version'] if 'version' in 对象 else 未提供,路径+'.version')
    if 语义版本.fullmatch(版本) is None:
        失败(路径+'.version','must be an exact SemVer version')
    发布时间=是整数秒(对象.get('publishTimestamp',未提供) if 'publishTimestamp' in 对象 else 未提供)
    if 发布时间 is None or 发布时间<0 or 发布时间>=最大发布时间戳:
        失败(路径+'.publishTimestamp','must be an integer number of Unix seconds in [0, 10^11)')
    来源=读来源(对象['source'] if 'source' in 对象 else 未提供,路径+'.source')
    引擎=可选(对象,'engines',路径,读引擎)
    return {
        'version':版本,
        'publishTimestamp':发布时间,
        'source':来源,
        'engines':{} if 引擎 is 未提供 else 引擎,
    }

def 预发布键(段):
    '数字段低于非数字段'
    if 段.isdigit():
        return (0,int(段))
    return (1,段)

def 版本序(版本):
    'SemVer 优先级元组。构建元数据不参与；发行版高于同号预发布'
    无构建=版本.split('+',1)[0]
    if '-' in 无构建:
        核心,预发布=无构建.split('-',1)
        预段=[]
        for 段 in 预发布.split('.'):
            预段.append(预发布键(段))
        发行=0
    else:
        核心=无构建
        预段=[]
        发行=1
    号=核心.split('.')
    return (int(号[0]),int(号[1]),int(号[2]),发行,tuple(预段))

def 版本序键(条目):
    '供降序排列使用的优先级'
    return 版本序(条目['version'])

def 版本表(值,路径):
    '读非空版本数组，拒绝重复，并按 SemVer 优先级降序排列'
    if type(值) is not list or len(值)==0:
        失败(路径,'must be a non-empty array')
    见到=set()
    已解析=[]
    for 序号,成员 in enumerate(值):
        位于=路径+'['+str(序号)+']'
        条目=读市场版本(成员,位于)
        if 条目['version'] in 见到:
            失败(位于+'.version','duplicates '+条目['version'])
        见到.add(条目['version'])
        已解析.append(条目)
    已解析.sort(key=版本序键,reverse=True)
    return 已解析
