'会话和宿主目录共用的权威查询与删除。读取走服务字段，变化走广播'
from ....工具.线程调度 import 排微任务

__all__=['创建目录源','目录源','目录变了']

目录变了='schedule/catalog-changed'#目录源换快照后广播


class 目录源:
    '目录的唯一所有者。删除返回 deleted、failed 或 pending'
    def __init__(自身,上下文,依赖):
        '播种空快照，并把远端变更与重连接到自己身上'
        自身.上下文=上下文
        自身.依赖=依赖
        自身.快照={'records':[],'status':'loading','deleting':[],'settled':False,'readRequest':0,'readSettled':0}
        自身.拆除列=[
            依赖['变更时'](自身.作废),
            依赖['重置时'](自身.作废),
        ]
        自身.生命周期=0
        自身.批处理中=False
        自身.飞行中=None
        自身.飞行请求号=0
        自身.作废()

    def 读快照(自身):
        '当前目录快照'
        return 自身.快照

    def 发布(自身,下一份):
        '换上快照并广播'
        自身.快照=下一份
        自身.上下文.广播(目录变了)

    def 拆除(自身):
        '卸掉远端订阅'
        for 拆除 in 自身.拆除列:
            拆除()
        自身.拆除列=[]

    def 读取(自身,请求号,当前代):
        '拉一次列表。传输失败和远端失败都变成可重试的 error'
        try:
            结果=自身.依赖['列出']()
        except Exception:
            if 当前代==自身.生命周期:
                自身.发布({**自身.快照,'status':'error'})
            return
        if 当前代!=自身.生命周期:
            return
        if 结果.get('ok'):
            自身.发布({**自身.快照,'records':结果['value'],'status':'ready','settled':True,'readSettled':请求号})
        else:
            自身.发布({**自身.快照,'status':'error'})

    def 刷新(自身,取代=False,起始=0):
        '同一轮里后到的请求共享这一次读取。取代则另开一次'
        请求号=自身.快照['readRequest']+1
        自身.发布({**自身.快照,'status':'loading','readRequest':请求号})
        if (not 取代) and 自身.批处理中 and 自身.飞行中 is not None and 自身.飞行请求号>起始:
            return
        if not 自身.批处理中:
            自身.批处理中=True
            def 清批():
                '这一轮提交结束'
                自身.批处理中=False
            排微任务(清批)
        当前代=自身.生命周期+1
        自身.生命周期=当前代
        待定=object()
        自身.飞行请求号=请求号
        自身.飞行中=待定
        def 收尾():
            '这次读取不再可加入'
            if 自身.飞行中 is 待定:
                自身.飞行中=None
        排微任务(收尾)
        自身.读取(请求号,当前代)

    def 作废(自身):
        '变更或断线重连要盖过正在进行的读取'
        自身.刷新(True)

    def 删除(自身,标识):
        '同一条正在删则 pending。确认后强制再读一次'
        if 标识 in 自身.快照['deleting']:
            return 'pending'
        开始代=自身.生命周期
        自身.发布({**自身.快照,'deleting':[*自身.快照['deleting'],标识]})
        try:
            结果=自身.依赖['删除'](标识)
        except Exception:
            if 开始代==自身.生命周期:
                留下=[值 for 值 in 自身.快照['deleting'] if 值!=标识]
                自身.发布({**自身.快照,'deleting':留下})
            return 'failed'
        if 开始代!=自身.生命周期:
            return 'deleted' if 结果.get('ok') else 'failed'
        留下=[值 for 值 in 自身.快照['deleting'] if 值!=标识]
        自身.发布({**自身.快照,'deleting':留下})
        if 结果.get('ok'):
            自身.刷新(True)
        return 'deleted' if 结果.get('ok') else 'failed'

    def 重试(自身,起始=0):
        '失败或写回之后再读。起始是调用方见过的请求序号'
        自身.刷新(False,起始)


def 创建目录源(上下文,依赖):
    '建一个目录源。寿命由调用方的副作用管'
    return 目录源(上下文,依赖)
