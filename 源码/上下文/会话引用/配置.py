'会话引用的配置。数值上限在加载时由会话引用配置非法拦住'
最大引用数=3#单条消息最多引用3个会话
默认候选上限=50
默认最大引用字节=65536
默认引用上下文比例=0.2#无显式字节预算时按窗口比例取值
会话引用配置字段=('maxReferences','candidateLimit','maxReferenceBytes','referenceContextFraction')
