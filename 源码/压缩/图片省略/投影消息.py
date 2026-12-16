__all__=['图片省略错误','省略消息图片']

from .异常 import 图片省略错误

def 省略消息图片(消息,下标列表):
    """把选中的图片出现投影成不可变已省略块。
    缺席或已省略则抛错"""
    图片下标=0
    命中数=0
    def 访问(块列表):
        '改写本层块；未改动则交还原列表'
        nonlocal 图片下标,命中数
        下一层=None
        下标=0
        for 块 in 块列表:
            投影块=块
            if 块['type']=='image':
                if 命中数<len(下标列表) and 图片下标==下标列表[命中数]:
                    if 'offloaded' in 块 and 块['offloaded'] is True:
                        raise 图片省略错误('image/offload: image index '+str(图片下标)+' is already offloaded')
                    投影块=dict(块)
                    投影块['offloaded']=True
                    命中数+=1
                图片下标+=1
            if 投影块 is not 块:
                if 下一层 is None:#第一次改写才复制前缀
                    下一层=list(块列表[0:下标])
                下一层.append(投影块)
            elif 下一层 is not None:
                下一层.append(投影块)
            下标+=1
        if 下一层 is None:
            return 块列表
        return 下一层
    内容=访问(消息['content'])
    if 命中数!=len(下标列表):
        raise 图片省略错误('image/offload: image index '+str(下标列表[命中数])+' does not exist')
    结果=dict(消息)
    结果['content']=内容
    return 结果
