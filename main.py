bl_info = {
    "name": "ZIG SIM Camera Controller",
    "author": "LazerKat",
    "version": (2, 3),
    "blender": (2, 93, 0),
    "location": "View3D > Sidebar > ZIG SIM",
    "description": "UDP receiver for ZIG SIM (iOS/Android)",
    "category": "Animation",
}
#
import bpy
import socket
import threading
import json
import math
import time
from mathutils import Quaternion, Vector

udp_socket = None
udp_thread = None
running = False

latest_quat = None
smoothed_quat = None
latest_accel = None
target_object_name = ""
rotation_offset = Quaternion((1, 0, 0, 0))
base_location = Vector((0.0, 0.0, 0.0))

quat_locked = False
accel_locked = False
local_ip = "Unknown"

_last_tick = 0.0
_last_keyed_quat = None
_last_keyed_loc = None
_last_key_frame = -999
_last_loc_key_frame = -999
_last_seen_frame = -999
_was_playing = False

_frame_smooth_quat = None
_frame_smooth_loc = None


def get_lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.2)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        if not ip.startswith("127."):
            return ip
    except Exception:
        pass
    try:
        return socket.gethostbyname(socket.gethostname())
    except Exception:
        return "Check your network"


def udp_listener(port):
    global udp_socket, running, latest_quat, latest_accel, quat_locked, accel_locked

    udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    udp_socket.bind(("0.0.0.0", port))
    udp_socket.settimeout(0.2)

    while running:
        try:
            data, addr = udp_socket.recvfrom(4096)
            text = data.decode("utf-8", errors="ignore")
            j = json.loads(text)
            sensor_data = None
            for k, v in j.items():
                if k.lower() == "sensordata" and isinstance(v, dict):
                    sensor_data = v
                    break
            if sensor_data is None:
                sensor_data = j

            quat_data = None
            for k, v in sensor_data.items():
                if "quat" in k.lower() and isinstance(v, dict):
                    quat_data = v
                    break

            if quat_data:
                def get_q(keys, default):
                    for kk in keys:
                        if kk in quat_data:
                            return float(quat_data[kk])
                    return default

                qx = get_q(["X", "x", "qx", "QX"], 0.0)
                qy = get_q(["Y", "y", "qy", "QY"], 0.0)
                qz = get_q(["Z", "z", "qz", "QZ"], 0.0)
                qw = get_q(["W", "w", "qw", "QW"], 1.0)
                latest_quat = (qw, qx, qy, qz)
                quat_locked = True

            accel_data = None
            for k, v in sensor_data.items():
                if "accel" in k.lower() and isinstance(v, dict):
                    accel_data = v
                    break

            if accel_data:
                def get_a(keys, default=0.0):
                    for kk in keys:
                        if kk in accel_data:
                            return float(accel_data[kk])
                    return default

                ax = get_a(["X", "x", "ax"], 0.0)
                ay = get_a(["Y", "y", "ay"], 0.0)
                az = get_a(["Z", "z", "az"], 0.0)
                latest_accel = (ax, ay, az)
                accel_locked = True

        except socket.timeout:
            continue
        except Exception:
            continue

    try:
        udp_socket.close()
    except:
        pass


def _time_alpha(smooth, dt):
    """Frame-rate independent smoothing alpha."""
    tau = 0.01 + (smooth ** 2) * 1.5
    if tau <= 0.0:
        return 1.0
    return max(0.001, min(1.0, 1.0 - math.exp(-dt / tau)))


def apply_transform():
    global smoothed_quat, latest_quat, latest_accel, target_object_name
    global _last_tick, _last_keyed_quat, _last_keyed_loc
    global _last_key_frame, _last_loc_key_frame
    global _last_seen_frame, _was_playing
    global _frame_smooth_quat, _frame_smooth_loc

    obj = bpy.data.objects.get(target_object_name) if target_object_name else None
    if not obj:
        return 0.01

    scene = bpy.context.scene
    fps = scene.render.fps / max(1, scene.render.fps_base)
    frame_dt = 1.0 / fps

    now = time.perf_counter()
    if _last_tick == 0.0:
        dt = frame_dt
    else:
        dt = min(now - _last_tick, frame_dt * 2.0)
    _last_tick = now

    smooth = scene.zigsim_smoothing

    cur_frame = scene.frame_current
    frame_changed = (cur_frame != _last_seen_frame)

    if scene.zigsim_key_only_playing:
        if frame_changed:
            _was_playing = True
    else:
        _was_playing = True

    can_key = scene.zigsim_auto_key and _was_playing

    alpha = _time_alpha(smooth, dt)

    if latest_quat is not None:
        target_q = rotation_offset @ Quaternion(latest_quat)
        if smoothed_quat is None:
            smoothed_quat = target_q.copy()
        else:
            smoothed_quat = smoothed_quat.slerp(target_q, alpha)

    if latest_accel is not None and scene.zigsim_use_accel:
        ax, ay, az = latest_accel
        scale = scene.zigsim_accel_scale
        target_loc = base_location + Vector((ax * scale, ay * scale, -az * scale))
        if _frame_smooth_loc is None:
            _frame_smooth_loc = obj.location.copy()
        _frame_smooth_loc = _frame_smooth_loc.lerp(target_loc, alpha)

    if frame_changed:
        if can_key:
            if smoothed_quat is not None:
                obj.rotation_mode = 'QUATERNION'
                obj.rotation_quaternion = smoothed_quat
                obj.keyframe_insert(data_path="rotation_quaternion", frame=cur_frame)
                _last_keyed_quat = smoothed_quat.copy()
                _last_key_frame = cur_frame

            if scene.zigsim_use_accel and _frame_smooth_loc is not None:
                obj.location = _frame_smooth_loc
                obj.keyframe_insert(data_path="location", frame=cur_frame)
                _last_keyed_loc = _frame_smooth_loc.copy()
                _last_loc_key_frame = cur_frame

        _last_seen_frame = cur_frame

    if smoothed_quat is not None:
        if obj.rotation_mode != 'QUATERNION':
            obj.rotation_mode = 'QUATERNION'
        if not (can_key and frame_changed):
            obj.rotation_quaternion = smoothed_quat

    if scene.zigsim_use_accel and _frame_smooth_loc is not None:
        if not (can_key and frame_changed):
            obj.location = _frame_smooth_loc

    hz = scene.zigsim_timer_hz if scene.zigsim_timer_hz > 0 else 60
    interval = max(1.0 / 120.0, min(1.0 / 15.0, 1.0 / hz))
    return interval


class ZIGSIM_OT_Start(bpy.types.Operator):
    bl_idname = "zigsim.start"
    bl_label = "Start ZIG SIM Listener"
    bl_description = "Start receiving UDP data from ZIG SIM"

    def execute(self, context):
        global running, udp_thread, target_object_name
        global latest_quat, smoothed_quat, latest_accel
        global quat_locked, accel_locked, base_location, local_ip
        global _last_tick, _last_keyed_quat, _last_keyed_loc
        global _last_key_frame, _last_loc_key_frame
        global _last_seen_frame, _was_playing
        global _frame_smooth_quat, _frame_smooth_loc

        if running:
            self.report({'WARNING'}, "Already running")
            return {'CANCELLED'}

        obj = context.active_object
        if obj is None:
            self.report({'ERROR'}, "Select a camera or object first")
            return {'CANCELLED'}

        port = context.scene.zigsim_port
        target_object_name = obj.name
        base_location = obj.location.copy()

        latest_quat = None
        smoothed_quat = None
        latest_accel = None
        quat_locked = False
        accel_locked = False

        _last_tick = 0.0
        _last_keyed_quat = None
        _last_keyed_loc = None
        _last_key_frame = -999
        _last_loc_key_frame = -999
        _last_seen_frame = context.scene.frame_current
        _was_playing = False
        _frame_smooth_quat = None
        _frame_smooth_loc = obj.location.copy()

        local_ip = get_lan_ip()
        running = True

        udp_thread = threading.Thread(target=udp_listener, args=(port,), daemon=True)
        udp_thread.start()

        if not bpy.app.timers.is_registered(apply_transform):
            bpy.app.timers.register(apply_transform)

        self.report({'INFO'}, f"Listening on {local_ip}:{port} -> {obj.name}")
        return {'FINISHED'}


class ZIGSIM_OT_Stop(bpy.types.Operator):
    bl_idname = "zigsim.stop"
    bl_label = "Stop ZIG SIM Listener"

    def execute(self, context):
        global running, udp_socket

        running = False
        if bpy.app.timers.is_registered(apply_transform):
            bpy.app.timers.unregister(apply_transform)

        if udp_socket:
            try:
                udp_socket.close()
            except:
                pass

        self.report({'INFO'}, "Stopped")
        return {'FINISHED'}


class ZIGSIM_OT_SetOffset(bpy.types.Operator):
    bl_idname = "zigsim.set_offset"
    bl_label = "Set Rotation Offset"
    bl_description = "Use current object rotation as zero offset"

    def execute(self, context):
        global rotation_offset
        obj = context.active_object
        if obj is None:
            return {'CANCELLED'}
        if obj.rotation_mode == 'QUATERNION':
            rotation_offset = obj.rotation_quaternion.copy()
        else:
            rotation_offset = obj.rotation_euler.to_quaternion()
        self.report({'INFO'}, "Rotation offset set")
        return {'FINISHED'}


class ZIGSIM_OT_ResetOffset(bpy.types.Operator):
    bl_idname = "zigsim.reset_offset"
    bl_label = "Reset Rotation Offset"

    def execute(self, context):
        global rotation_offset
        rotation_offset = Quaternion((1, 0, 0, 0))
        self.report({'INFO'}, "Rotation offset reset")
        return {'FINISHED'}


class ZIGSIM_OT_ResetPos(bpy.types.Operator):
    bl_idname = "zigsim.reset_pos"
    bl_label = "Reset Base Position"
    bl_description = "Set current object location as the neutral acceleration position"

    def execute(self, context):
        global base_location
        obj = context.active_object
        if obj:
            base_location = obj.location.copy()
            self.report({'INFO'}, "Base position updated")
        return {'FINISHED'}


class ZIGSIM_OT_RefreshIP(bpy.types.Operator):
    bl_idname = "zigsim.refresh_ip"
    bl_label = "Refresh IP"

    def execute(self, context):
        global local_ip
        local_ip = get_lan_ip()
        self.report({'INFO'}, f"LAN IP: {local_ip}")
        return {'FINISHED'}


class ZIGSIM_PT_Panel(bpy.types.Panel):
    bl_label = "ZIG SIM Camera"
    bl_idname = "ZIGSIM_PT_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "ZIG SIM"

    def draw(self, context):
        layout = self.layout
        scene = context.scene

        box = layout.box()
        row = box.row(align=True)
        row.label(text=f"PC IP: {local_ip}")
        row.operator("zigsim.refresh_ip", text="", icon='FILE_REFRESH')

        layout.prop(scene, "zigsim_port")

        row = layout.row(align=True)
        row.operator("zigsim.start", text="Start", icon='PLAY')
        row.operator("zigsim.stop", text="Stop", icon='PAUSE')

        layout.separator()

        layout.prop(scene, "zigsim_smoothing", slider=True)
        layout.prop(scene, "zigsim_timer_hz", slider=True)
        layout.prop(scene, "zigsim_fps_info", text="FPS")

        layout.separator()

        layout.prop(scene, "zigsim_use_accel", text="Move with Acceleration")
        if scene.zigsim_use_accel:
            layout.prop(scene, "zigsim_accel_scale", slider=True)
            layout.operator("zigsim.reset_pos", text="Reset Base Position")

        layout.separator()

        box = layout.box()
        box.label(text="Keyframing")
        box.prop(scene, "zigsim_auto_key", text="Record Keyframes")
        if scene.zigsim_auto_key:
            box.prop(scene, "zigsim_key_only_playing", text="Only While Playing")
        layout.separator()

        row = layout.row(align=True)
        row.operator("zigsim.set_offset", text="Set Offset")
        row.operator("zigsim.reset_offset", text="Reset Offset")

        layout.separator()

        box = layout.box()
        box.label(text=f"Rotation: {'Active' if quat_locked else 'Waiting...'}")
        box.label(text=f"Acceleration: {'Active' if accel_locked else 'Waiting...'}")
        if latest_accel:
            box.label(text=f"Accel X:{latest_accel[0]:.2f} Y:{latest_accel[1]:.2f} Z:{latest_accel[2]:.2f}")


classes = (
    ZIGSIM_OT_Start,
    ZIGSIM_OT_Stop,
    ZIGSIM_OT_SetOffset,
    ZIGSIM_OT_ResetOffset,
    ZIGSIM_OT_ResetPos,
    ZIGSIM_OT_RefreshIP,
    ZIGSIM_PT_Panel,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)

    bpy.types.Scene.zigsim_port = bpy.props.IntProperty(
        name="UDP Port", default=50000, min=1024, max=65535,
    )
    bpy.types.Scene.zigsim_smoothing = bpy.props.FloatProperty(
        name="Smoothing", default=0.20, min=0.0, max=1.0,
        description="Higher = smoother glide. Applied per unit of real time.",
    )
    bpy.types.Scene.zigsim_use_accel = bpy.props.BoolProperty(
        name="Use Acceleration", default=False,
    )
    bpy.types.Scene.zigsim_accel_scale = bpy.props.FloatProperty(
        name="Accel Scale", default=0.5, min=0.0, max=10.0,
    )
    bpy.types.Scene.zigsim_timer_hz = bpy.props.IntProperty(
        name="Timer Hz", default=60, min=15, max=120,
        description="How often the receiver updates the object. Lower = less CPU",
    )
    bpy.types.Scene.zigsim_auto_key = bpy.props.BoolProperty(
        name="Record Keyframes", default=True,
        description="Insert keyframes as data arrives (independent of Auto Keying)",
    )
    bpy.types.Scene.zigsim_key_only_playing = bpy.props.BoolProperty(
        name="Only While Playing", default=True,
        description="Only insert keyframes while the timeline is advancing",
    )
    bpy.types.Scene.zigsim_fps_info = bpy.props.IntProperty(
        name="FPS", default=24, min=1, max=240,
        description="Read-only info: scene FPS used for baking",
    )

    global local_ip
    local_ip = get_lan_ip()


def unregister():
    global running, udp_socket

    running = False
    if udp_socket:
        try:
            udp_socket.close()
        except:
            pass

    if bpy.app.timers.is_registered(apply_transform):
        bpy.app.timers.unregister(apply_transform)

    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)

    del bpy.types.Scene.zigsim_port
    del bpy.types.Scene.zigsim_smoothing
    del bpy.types.Scene.zigsim_use_accel
    del bpy.types.Scene.zigsim_accel_scale
    del bpy.types.Scene.zigsim_timer_hz
    del bpy.types.Scene.zigsim_auto_key
    del bpy.types.Scene.zigsim_key_only_playing
    del bpy.types.Scene.zigsim_fps_info


if __name__ == "__main__":
    register()
