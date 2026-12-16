'SQLite 后端的会话句柄。句柄只做读写与租约，已落盘条数由协调器唯一持有'
import threading
from ..会话持久化 import 会话持久化修订
from ..会话持久化 import 会话只读错误,会话句柄已关闭错误
from ..会话持久化 import 物化追加批
from ..会话持久化_jsonl import jsonl写者登记#写者登记与物理介质无关，直接复用
from ...基础设施.通用工具 import 最大安全整数

__all__=['sqlite会话句柄']


class sqlite会话句柄:
    '一条通向 SQLite 已存会话的打开通道：读切片、追加、刷盘、关闭'
    def __init__(自身,持久化,标识,会话头,访问,继承事件数,已物化,租约=None):
        '记下身份、访问与打开时的物理事实'
        自身._持久化=持久化
        自身.id=标识
        自身.header=会话头
        自身.access=访问
        自身.inheritedEventCount=继承事件数
        自身.已物化=已物化
        自身._租约=租约
        自身._写锁=threading.Lock()
        自身._关闭中=None

    def 读取事件切片(自身,偏移=0,长度=None,选项=None):
        '读一段连续逻辑事件'
        自身._断言打开('read')
        if isinstance(偏移,bool) or not isinstance(偏移,int) or 偏移<0:
            raise TypeError(f'读取偏移必须是非负安全整数，收到 {偏移!r}')
        if 长度 is None:
            长度=最大安全整数
        if isinstance(长度,bool) or not isinstance(长度,int) or 长度<0:
            raise TypeError(f'读取长度必须是非负安全整数，收到 {长度!r}')
        if 自身.access=='write' and not 自身.已物化:
            return {'eventState':'detached','events':[]}#还没落盘的写句柄
        if not 自身.已物化 and not 自身._持久化._存储.库().是否存在(自身.id):
            return {'eventState':'detached','events':[]}#还没落盘的挂起会话
        return {'eventState':'detached','events':自身._持久化._存储.读取(自身.id,偏移,长度)}

    def 追加(自身,事件列表,选项=None):
        '耐久追加连续批次。连续性由协调器按它的游标判断'
        自身._断言打开('append')
        if 自身.access!='write':
            raise 会话只读错误(自身.id,'append')
        批次=物化追加批(事件列表)
        if len(批次)==0:
            return
        with 自身._写锁:
            自身._确保租约()
            自身._持久化.经协调器追加(自身,批次)
            if not 自身.已物化:
                自身.已物化=True
                自身._持久化.写者登记.已物化(自身.id)

    def 刷盘(自身,选项=None):
        '耐久屏障。尚未落盘时写一份只有头的会话'
        自身._断言打开('flush')
        if 自身.access!='write':
            raise 会话只读错误(自身.id,'flush')
        if 自身.已物化:
            return
        with 自身._写锁:
            自身._确保租约()
            自身._持久化.持久化头(自身.header,自身.inheritedEventCount)
            自身.已物化=True
            自身._持久化.写者登记.已物化(自身.id)

    def 关闭(自身):
        '释租并注销簿记。幂等'
        if 自身._关闭中 is not None:
            return
        自身._关闭中=True
        失败列表=[]
        try:
            if 自身._租约 is not None:
                自身._租约.释放()
        except BaseException as 错误:
            失败列表.append(错误)
        try:
            自身._持久化.释放句柄(自身,自身.已物化)
        except BaseException as 错误:
            失败列表.append(错误)
        if len(失败列表)>1:
            raise ExceptionGroup(f'会话 {自身.id!r} 关闭时释租与簿记都失败了',失败列表)
        if len(失败列表)==1:
            raise 失败列表[0]

    def _确保租约(自身):
        '首次耐久写前持有跨进程写锁'
        if 自身._租约 is None:
            自身._租约=自身._持久化.取得写租约(自身.header)

    def _断言打开(自身,操作):
        '已关闭拒绝'
        if 自身._关闭中 is not None:
            raise 会话句柄已关闭错误(自身.id,操作)
