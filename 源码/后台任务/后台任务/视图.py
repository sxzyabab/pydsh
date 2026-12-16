'任务生命周期和输出通道。这是协议值，不是字段名清单'
任务状态=frozenset(('running','stopping','completed','killed','failed'))
任务通道=frozenset(('stdout','stderr','log'))
终态=frozenset(('completed','killed','failed'))

__all__=['任务状态','任务通道','终态']
