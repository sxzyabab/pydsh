class 设置错误(Exception):
    '设置校验失败时抛出。路径前缀由抛校验失败拼上'


def 抛校验失败(消息,路径=None):
    '按 schemastery 的 ValidationError 拼上路径前缀后抛出'
    #前缀从 $ 起。对象键加点，数组下标加方括号。开头的点按上游剥掉
    前缀='$'
    if 路径 is not None:
        for 段 in 路径:
            if isinstance(段,str):
                前缀=前缀+'.'+段
            else:
                前缀=前缀+'['+str(段)+']'
    if 前缀.startswith('.'):
        前缀=前缀[1:]
    if 前缀=='$':
        全文=消息
    else:
        全文=前缀+' '+消息
    raise 设置错误(全文)
