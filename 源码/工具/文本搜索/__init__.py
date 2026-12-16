'内存列表的多语言模糊搜索。短名走子串或词首子序列，长文本只走连续子串'
import unicodedata

__all__=['本地化取值','文本搜索索引']

#档位底分。子序列命中再加 [0,1) 的对齐分。精确的 1 留给前缀档
模糊前缀=4
模糊子串=3
模糊子序列=2
子串档=1

#分解去不掉笔画的字母，按上游固定表收成基字母
笔画表={
    'ø':'o','Ø':'O','ł':'l','Ł':'L','đ':'d','Đ':'D',
    'ð':'d','Ð':'D','ı':'i','ħ':'h','Ħ':'H','ŧ':'t','Ŧ':'T',
}

def 本地化取值(文本):
    '纯字符串收成一项。字典收每种语言的值。没有文本时为空'
    if 文本 is None:
        return []
    if isinstance(文本,str):
        return [文本]
    return list(文本.values())

def 是无空格文字(字):
    '汉字、假名、谚文不靠空格分词，每个字都是词首'
    码=ord(字)
    if 0x3400<=码<=0x4DBF or 0x4E00<=码<=0x9FFF or 0xF900<=码<=0xFAFF:
        return True
    if 0x3040<=码<=0x30FF:
        return True
    if 0x1100<=码<=0x11FF or 0xAC00<=码<=0xD7AF:
        return True
    return False

def 是词首(文本,下标):
    '串首、分隔符之后、驼峰抬升、无空格文字的当前字'
    if 下标==0:
        return True
    字=文本[下标]
    前=文本[下标-1]
    if not 前.isalnum():
        return True
    if 是无空格文字(字):
        return True
    return 字.isupper() and 前.islower()

def 去标记(值):
    '可打印 ASCII 原样返回。其余去掉宽度和拉丁变音，大小写留着认驼峰'
    if 值.isascii() and 值.isprintable():
        return 值
    拆=unicodedata.normalize('NFKD',值)
    去=''.join(字 for 字 in 拆 if not 0x0300<=ord(字)<=0x036F)
    合=unicodedata.normalize('NFKC',去)
    return ''.join(笔画表.get(字,字) for 字 in 合)

class 查询词:
    '一个查询词的去标记形态和折叠形态'
    def __init__(自身,去标记文本,折叠文本):
        '两种形态同时收下，后面分档不再各算一遍'
        自身.去标记文本=去标记文本
        自身.折叠文本=折叠文本

class 准备好的名称:
    '一条模糊键。词首和从词首切开的尾巴在第一次子序列尝试时补上'
    def __init__(自身,去标记文本):
        '折叠形态这里就能定。词首先空着'
        自身.去标记文本=去标记文本
        自身.折叠文本=去标记文本.lower()
        自身.词首=None
        自身.尾部={}

class 准备好的键:
    '一条目准备好的模糊键和子串键'
    def __init__(自身,模糊,子串):
        '两类键分开。空串和缺值在准备时已经丢掉'
        自身.模糊=模糊
        自身.子串=子串

class 准备工作:
    '这一份索引收过的原文字符串。更新时按原文复用'
    def __init__(自身):
        '模糊键存准备好的名称，子串键存折叠文本'
        自身.模糊={}
        自身.子串={}

def 按序出现(词,文本):
    '词里每个字都按顺序能在文本里找到'
    位置=0
    for 字 in 词:
        位置=文本.find(字,位置)
        if 位置<0:
            return False
        位置+=len(字)
    return True

def 名称子序列分(词,名称):
    '只认从词首对齐的子序列。对不上就没有分'
    if not 按序出现(词.折叠文本,名称.折叠文本):
        return None
    if 名称.词首 is None:
        词首=[]
        下标=0
        for 字 in 名称.去标记文本:
            if 是词首(名称.去标记文本,下标):
                词首.append(下标)
            下标+=len(字)
        名称.词首=词首
    首字=词.去标记文本[0].lower()
    最好=None
    for 起点 in 名称.词首:
        if 名称.去标记文本[起点].lower()!=首字:
            continue
        尾=名称.尾部.get(起点)
        if 尾 is None:
            尾=名称.去标记文本[起点:]
            名称.尾部[起点]=尾
        尾折=尾.lower()
        下标=0
        末=0
        对齐=True
        第几个=0
        for 字 in 词.折叠文本:
            找到=尾折.find(字,下标)
            if 找到<0 or (第几个==0 and 找到!=0):
                对齐=False
                break
            末=找到
            下标=找到+len(字)
            第几个+=1
        if not 对齐:
            continue
        跨度=末+1
        紧密=len(词.折叠文本)/跨度
        靠前=1/(1+起点)
        #连续度为主、词首越靠前越高。封顶 0.99，避免和前缀档的 1 相撞
        分=min(0.99,紧密*0.85+靠前*0.15)
        最好=分 if 最好 is None else max(最好,分)
    return 最好

def 准备一条(键字典,沿用,落入):
    '空串和缺值不参与。同一原文字符串沿用已经准备好的结果'
    模糊=[]
    for 值 in 键字典.get('fuzzy') or []:
        if not isinstance(值,str) or 值=='':
            continue
        名称=落入.模糊.get(值)
        if 名称 is None and 沿用 is not None:
            名称=沿用.模糊.get(值)
        if 名称 is None:
            名称=准备好的名称(去标记(值))
        落入.模糊[值]=名称
        模糊.append(名称)
    子串=[]
    for 值 in 键字典.get('substring') or []:
        if not isinstance(值,str) or 值=='':
            continue
        折叠值=落入.子串.get(值)
        if 折叠值 is None and 沿用 is not None:
            折叠值=沿用.子串.get(值)
        if 折叠值 is None:
            折叠值=去标记(值).lower()
        落入.子串[值]=折叠值
        子串.append(折叠值)
    return 准备好的键(模糊,子串)

def 词得分(词,键):
    '一个词在一条上的最高档。都对不上就没有分'
    最好=None
    for 名称 in 键.模糊:
        位置=名称.折叠文本.find(词.折叠文本)
        if 位置==0:
            候选=模糊前缀
        elif 位置>0:
            候选=模糊子串
        else:
            子序列=名称子序列分(词,名称)
            if 子序列 is None:
                continue
            候选=模糊子序列+子序列
        最好=候选 if 最好 is None else max(最好,候选)
    for 文本 in 键.子串:
        if 词.折叠文本 in 文本:
            最好=子串档 if 最好 is None else max(最好,子串档)
    return 最好

class 文本搜索索引:
    '按引用持有条目列表。列表或键变了要换一份新索引'
    def __init__(自身,条目,取键,沿用=None):
        '建的时候每条调用一次取键'
        准备=准备工作()
        键列表=[]
        for 条目项 in 条目:
            键列表.append(准备一条(取键(条目项),沿用,准备))
        自身.条目=条目
        自身.键=键列表
        自身.准备=准备

    def 更新(自身,条目,取键):
        '完整新列表做成新索引。本索引准备过的原文字符串会复用'
        return 文本搜索索引(条目,取键,自身.准备)

    def 搜索(自身,查询):
        '空白查询返回建索引时的列表本身。否则总分高的在前，同分保持原顺序'
        词列表=[]
        for 段 in 查询.strip().split():
            去=去标记(段)
            折=去.lower()
            if 折=='':
                continue
            词列表.append(查询词(去,折))
        if len(词列表)==0:
            return 自身.条目
        排名=[]
        序号=0
        for 键 in 自身.键:
            总分=0
            命中=True
            for 词 in 词列表:
                一分=词得分(词,键)
                if 一分 is None:
                    命中=False
                    break
                总分+=一分
            if 命中:
                排名.append((-总分,序号))
            序号+=1
        排名.sort()
        return [自身.条目[项[1]] for 项 in 排名]
