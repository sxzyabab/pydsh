'组件共用的落点与身份比较'
__all__=['同引用','落地']


def 同引用(左,右):
    '长度与每项 is 都成立'
    return len(左)==len(右) and all(甲 is 乙 for 甲,乙 in zip(左,右))


def 落地(页面,值):
    '描述换成页面节点。已经是页面节点就原样返回'
    if 值 is None:
        return None
    if getattr(type(值),'元素标识',None) is not None:
        return 页面.创建元素(值)
    return 值
