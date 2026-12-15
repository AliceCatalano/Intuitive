"""Create the CSVs the grasp detector needs from the .bag file, only where they are missing.

Run inside ros_env:   python claude_bag_to_csv.py
Existing files are never overwritten.
"""
import csv, glob, os, re
from rosbags.rosbag1 import Reader
from rosbags.typesys import Stores, get_typestore, get_types_from_msg

IR_ROOT = os.path.expanduser("~/Desktop/Intuitive/BehavioraldVRKData/IR_SaveData")
SUBJECTS = ['IR%02d' % i for i in (2,4,5,6,7,8,9,10,11,12,13,14,16,17,18,19,21,22,23,24,25)]
TOPICS = {'mtml_joint_state':  '/MTML/gripper/measured_js',
          'mtmr_joint_state':  '/MTMR/gripper/measured_js',
          'needle_rigid_body': '/ambf/env/Needle/State'}
JOINT_HEAD  = ['t', 'names', 'position[]', 'velocity[]', 'effort[]']
NEEDLE_HEAD = 't,x,y,z,qx,qy,qz,qw,vx,vy,vz,wx,wy,wz'.split(',')


def read_bag(bag, names):
    """Return {csv name: rows} for the requested CSVs. t = header stamp in seconds."""
    store = get_typestore(Stores.ROS1_NOETIC)
    out = {}
    with Reader(bag) as r:
        for name in names:
            conns = [c for c in r.connections if c.topic == TOPICS[name]]
            if not conns:
                continue
            for c in conns:
                text = getattr(c.msgdef, 'data', c.msgdef)
                store.register(get_types_from_msg(text, c.msgtype))
            rows = []
            for c, _, raw in r.messages(connections=conns):
                m = store.deserialize_ros1(raw, c.msgtype)
                t = m.header.stamp.sec + m.header.stamp.nanosec * 1e-9
                if name == 'needle_rigid_body':
                    p, q = m.pose.position, m.pose.orientation
                    v, w = m.twist.linear, m.twist.angular
                    rows.append([t, p.x, p.y, p.z, q.x, q.y, q.z, q.w, v.x, v.y, v.z, w.x, w.y, w.z])
                else:
                    rows.append([t, '', float(m.position[0]) if len(m.position) else '', '', ''])
            out[name] = rows
    return out


def main():
    made = 0
    for s in SUBJECTS:
        for trial in sorted(glob.glob(f'{IR_ROOT}/{s}_SaveData/*_scenario*')):
            if not os.path.isdir(trial) or not re.match(r'ir\d+_\d+_\d+_', os.path.basename(trial), re.I):
                continue
            adir = os.path.join(trial, 'analysis')
            need = [n for n in TOPICS if not os.path.exists(f'{adir}/{n}.csv')]
            if not need:
                continue
            bags = [b for b in glob.glob(f'{trial}/Kinematic_data/*.bag') if os.path.getsize(b) > 1e5]
            if not bags:
                print(f'{os.path.basename(trial)}: missing {need}, no usable bag')
                continue
            try:
                data = read_bag(bags[0], need)
            except Exception as e:
                print(f'{os.path.basename(trial)}: cannot read bag ({type(e).__name__}: {e})')
                continue
            os.makedirs(adir, exist_ok=True)
            for name, rows in data.items():
                if not rows:
                    continue
                with open(f'{adir}/{name}.csv', 'x', newline='') as f:
                    w = csv.writer(f, lineterminator='\n')
                    w.writerow(NEEDLE_HEAD if name == 'needle_rigid_body' else JOINT_HEAD)
                    w.writerows(rows)
                made += 1
            print(f'{os.path.basename(trial)}: wrote {sorted(data)}')
    print(f'\n{made} CSV files created')


if __name__ == '__main__':
    main()
