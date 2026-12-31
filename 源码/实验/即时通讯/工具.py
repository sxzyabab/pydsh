'im_ 系列工具与其提示词段落：im_read、im_history、im_members、im_send、im_reply、im_send_file、im_read_image 与 im_read_file'
from __future__ import annotations

__all__=['工具名单','工具段落名','工具段落顺序','工具宿主','聊天说明']

工具段落名='tool:im'
工具段落顺序=80

工具名单=('im_read','im_history','im_members','im_send','im_reply','im_send_file','im_read_image','im_read_file')

聊天说明='聊天键（机器人|聊天标识）或裸聊天标识；省略就用你的主场聊天。'


class 工具宿主:
    '工具需要的那一份宿主面。全部是本包内的对象，属性名用中文'

    def __init__(自身,发送:object,读取消息:object,成员:object,机器人:object,会话宿主:object,历史:object,输出:object,媒体:object):
        '逐项记下，不做转发包装'
        自身.发送=发送
        自身.读取消息=读取消息
        自身.成员=成员
        自身.机器人=机器人
        自身.会话宿主=会话宿主
        自身.历史=历史
        自身.输出=输出
        自身.媒体=媒体
