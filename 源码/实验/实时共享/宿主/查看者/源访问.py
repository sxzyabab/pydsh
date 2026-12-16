'源会话上的约束层。查看者发起的轮次才受它限制'
import threading
from dataclasses import dataclass as 数据类
__all__=['创建源访问','激活会话']

@数据类(frozen=True)
class 源访问面:
    '源会话约束上的操作'
    已约束:object
    应用:object
    调和会话:object
    准备源会话:object
    为读者准备:object
    记下查看者轮次:object

def 激活会话(上下文,会话标识):
    '用宿主自己的会话查找把冷会话叫起来。没有查找就什么也不做'
    会话=上下文.get('sessions')
    if 会话 is None:
        上下文.日志.警告('缺 sessions，冷会话激活未注册')
        return
    获取会话=getattr(会话,'get',None)
    if 获取会话 is None:
        return
    获取会话(会话标识)

def 创建源访问(依赖):
    '按会话记下是不是查看者轮次。分享都停了就放开'
    约束={}
    轮次={}

    def 已约束(分享标识):
        分享=依赖['ownerShares'].get(分享标识)
        if 分享 is None:
            return False
        return 约束.get(分享['sessionId']) is True

    def 应用(分享,就绪,触发):
        '这份分享还在，源会话就挂着约束。写档才标可写'
        if 依赖['disposed']():
            return
        约束[分享['sessionId']]=True
        依赖['accessChanged']()

    def 调和会话(会话标识):
        '没有任何还没过期的分享指向它时，拿掉约束'
        还有=False
        for 分享 in 依赖['ownerShares'].values():
            if 分享['sessionId']==会话标识:
                还有=True
        if not 还有:
            约束.pop(会话标识,None)
        依赖['accessChanged']()

    def 准备源会话(会话标识,原因):
        激活会话(依赖['ctx'],会话标识)

    def 为读者准备(分享标识):
        分享=依赖['ownerShares'].get(分享标识)
        if 分享 is None:
            return
        threading.Thread(target=lambda:准备源会话(分享['sessionId'],'reader'),daemon=True).start()

    def 记下查看者轮次(会话标识,轮次号,查看者开始):
        当前=轮次.get(会话标识)
        if 当前 is None or 当前['turn']!=轮次号:
            轮次[会话标识]={'turn':轮次号,'confined':查看者开始}
            return
        if not 当前['confined'] and 查看者开始:
            当前['confined']=True

    return 源访问面(已约束,应用,调和会话,准备源会话,为读者准备,记下查看者轮次)
