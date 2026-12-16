__all__=['轨迹节点']

def 轨迹节点(上下文,锚点序号,数据):
    '把一条贡献包进引擎拥有的 target 信封'
    起点=上下文.get('start')
    位置=None
    if isinstance(起点,dict):
        位置=起点.get('location')
    if 位置 is None:
        位置={'kind':'unresolved'}#尚未定位
    return {
        'key':上下文['key'],
        'kind':上下文['kind'],
        'id':上下文['id'],
        'target':'trajectory',
        'anchorSeq':锚点序号,
        'location':位置,
        'data':数据,
    }
