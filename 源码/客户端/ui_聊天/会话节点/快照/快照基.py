__all__=[
    '空键','空回合','空项','空列表','空贡献','文档位置在后',
    '引用相同','缓存源','锚序号','步骤键','更新索引',
]

空键=[]
空回合=[]
空项=[]
空列表=[]
空贡献={'anchorSeq':0,'nodes':空列表,'partial':None,'running':None}
文档位置在后=4


def 引用相同(左,右):
    '长度和每一项身份都一样'
    if len(左)!=len(右):
        return False
    下标=0
    for 值 in 左:
        if 值 is not 右[下标]:
            return False
        下标+=1
    return True


def 缓存源(表,键,创建):
    '同一个键始终是同一份源'
    if 键 not in 表:
        表[键]=创建()
    return 表[键]


def 锚序号(节点):
    '排序用的锚'
    序号=节点.get('anchorSeq') if isinstance(节点,dict) else 0
    if isinstance(序号,bool) or not isinstance(序号,(int,float)):
        return 0
    return 序号


def 步骤键(回合,步):
    '回合和步骤合成索引键'
    return str(回合)+':'+str(步)


def 更新索引(先前,下一可变):
    '成员列表没变就留着旧引用'
    下一={}
    键集=set(先前.keys())
    键集.update(下一可变.keys())
    for 键 in 键集:
        之前=先前.get(键,空键)
        候选=下一可变.get(键,空键)
        值=之前 if 引用相同(之前,候选) else 候选
        if len(候选)>0:
            下一[键]=值
    return 下一
