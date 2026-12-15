% claude_update_NeedleTimes_IR.m
% Adds needle entry/exit times to NeedlePassageTimes_IR.mat ONLY for repetitions that have none yet (new CSV files).
% Repetitions that already have a value, including the hand corrections made with Fix_NeedlePassageTimes.m, are not touched.
% Detection = Suture_Times_IR.m (same functions, copied below). A dated backup of the .mat is written first.
clear; clc;

base_path = '/home/acatalano/Desktop/Intuitive/BehavioraldVRKData/IR_SaveData';
mat_path  = '/home/acatalano/Desktop/Intuitive/DataStructures/NeedlePassageTimes_IR.mat';
tip_offset_local = [0.00661780871450901, 0.0069734565913677216, 0.0];

A = load(mat_path);
EntryTimes = A.EntryTimes;   ExitTimes = A.ExitTimes;   subjects = A.subjects;
backup = strrep(mat_path, '.mat', ['_backup_' datestr(now, 'yyyymmdd_HHMMSS') '.mat']);
copyfile(mat_path, backup);
sc = load_scenario_coordinates();
nNew = 0;   toCheck = {};

for s = 1:numel(subjects)
    subj = char(subjects{s});
    dirs = dir(fullfile(base_path, [subj '_SaveData'], [lower(subj) '_*_scenario*']));
    dirs = dirs([dirs.isdir]);
    for d = 1:numel(dirs)
        tok = regexp(dirs(d).name, [lower(subj) '_(\d+)_(\d+)_scenario\d+'], 'tokens', 'once');
        if isempty(tok), continue; end
        isc = str2double(tok{1});   tr = str2double(tok{2});
        if isc < 1 || isc > 6 || tr < 1 || tr > 10, continue; end
        old = [reshape(EntryTimes(s, isc, tr, :), 1, []), reshape(ExitTimes(s, isc, tr, :), 1, [])];
        if any(~isnan(old)), continue; end                      % already has times: keep them
        f = fullfile(dirs(d).folder, dirs(d).name, 'analysis', 'needle_rigid_body.csv');
        if ~exist(f, 'file'), continue; end

        M = readmatrix(f);
        M = M(all(~isnan(M(:, 2:8)), 2), :);
        if isempty(M), continue; end
        t = M(:, 1) - M(1, 1);   P = M(:, 2:4);   Q = M(:, 5:8);
        tip = zeros(size(P));
        for k = 1:size(P, 1), tip(k, :) = P(k, :) + (quat2rotm_ros(Q(k, :)) * tip_offset_local')'; end

        en = nan(1, 4);   ex = nan(1, 4);
        for i = 1:4
            [hit, th] = check_square_hit(sc(isc).en(i, :), sc(isc).en_q(i, :), tip, t);
            if hit, en(i) = th(1); end
            [hit, th] = check_square_hit(sc(isc).ex(i, :), sc(isc).ex_q(i, :), tip, t);
            if hit && ~isnan(en(i))
                th = th(th > en(i) + 0.3);
                if ~isempty(th), ex(i) = th(end); end
            end
        end
        if all(isnan([en ex])), continue; end
        EntryTimes(s, isc, tr, :) = en;   ExitTimes(s, isc, tr, :) = ex;   nNew = nNew + 1;
        fprintf('%s | Sc%d Rep%d | en=[%s] ex=[%s]\n', subj, isc, tr, num2str(en, '%7.2f'), num2str(ex, '%7.2f'));
        e1 = en(~isnan(en));   x1 = ex(~isnan(ex));
        if any(diff(e1) <= 0) || any(diff(x1) <= 0), toCheck{end+1} = sprintf('%s Sc%d Rep%d', subj, isc, tr); end %#ok<SAGROW>
    end
end

save(mat_path, 'EntryTimes', 'ExitTimes', 'subjects');
fprintf('\n%d repetitions added. Backup: %s\n', nNew, backup);
fprintf('Points out of order (check by hand, Fix_NeedlePassageTimes.m): %d\n', numel(toCheck));
fprintf('   %s\n', toCheck{:});


function [is_hit, hit_times] = check_square_hit(pos, quat, traj, time_vec)
    R  = quat2rotm_ros(quat);
    N  = R(:,3)';
    U  = R(:,1)';
    V  = R(:,2)';

    is_hit    = false;
    hit_times = [];
    tol_hit   = 0.0035;

    V_diff     = traj - pos;
    dist_plane = V_diff * N';

    crossings = find(dist_plane(1:end-1) .* dist_plane(2:end) <= 0);
    for k = 1:length(crossings)
        idx = crossings(k);
        d1  = dist_plane(idx);
        d2  = dist_plane(idx+1);
        if abs(d1 - d2) < 1e-9
            p_int = traj(idx,:);
            t     = 0;
        else
            t     = d1 / (d1 - d2);
            p_int = traj(idx,:) + t * (traj(idx+1,:) - traj(idx,:));
        end
        dx = dot(p_int - pos, U);
        dy = dot(p_int - pos, V);
        if abs(dx) <= tol_hit && abs(dy) <= tol_hit
            is_hit  = true;
            t_exact = time_vec(idx) + t * (time_vec(idx+1) - time_vec(idx));
            hit_times = [hit_times, t_exact];
        end
    end

    if ~is_hit
        close_idx = abs(dist_plane) < 0.0015;
        if any(close_idx)
            pts_close = V_diff(close_idx,:);
            t_close   = time_vec(close_idx);
            dx_all    = pts_close * U';
            dy_all    = pts_close * V';
            valid     = find(abs(dx_all) <= tol_hit & abs(dy_all) <= tol_hit);
            if ~isempty(valid)
                is_hit    = true;
                hit_times = [hit_times, t_close(valid(end))];
            end
        end
    end

    if ~isempty(hit_times)
        hit_times = sort(hit_times);
    end
end

function R = quat2rotm_ros(q)
    qx=q(1); qy=q(2); qz=q(3); qw=q(4);
    R = [1-2*qy^2-2*qz^2,  2*qx*qy-2*qz*qw,  2*qx*qz+2*qy*qw;
         2*qx*qy+2*qz*qw,  1-2*qx^2-2*qz^2,  2*qy*qz-2*qx*qw;
         2*qx*qz-2*qy*qw,  2*qy*qz+2*qx*qw,  1-2*qx^2-2*qy^2];
end

function sc = load_scenario_coordinates()
    sc = struct();
    sc(1).en   = [0.095507,0.303072,0.744329;0.084056,0.310882,0.744510;0.074079,0.320614,0.744360;0.065357,0.330518,0.743830];
    sc(1).ex   = [0.102433,0.310088,0.744690;0.090912,0.318677,0.743770;0.081464,0.327478,0.743529;0.073698,0.336704,0.744788];
    sc(1).en_q = [0.17297,-0.42130,0.33812,0.82356;0.21203,-0.40305,0.41449,0.78789;0.16947,-0.42272,0.33129,0.82633;0.14597,-0.47479,0.25646,0.82914];
    sc(1).ex_q = [-0.17862,0.41893,0.34918,0.81893;-0.20633,0.40600,0.40334,0.79366;-0.17633,0.41990,0.34470,0.82083;-0.14910,0.42071,0.29893,0.84344];
    sc(2).en   = [0.085416,0.297240,0.744330;0.080164,0.310067,0.744510;0.077199,0.323685,0.744360;0.075378,0.336756,0.743830];
    sc(2).ex   = [0.095062,0.299278,0.744690;0.090180,0.312794,0.743770;0.087144,0.325344,0.743530;0.085747,0.337322,0.744788];
    sc(2).en_q = [0.044476,-0.453251,0.086943,0.886016;0.087140,-0.447013,0.170342,0.873824;0.040722,-0.453603,0.079604,0.886706;0.003232,-0.496722,0.007130,0.867874];
    sc(2).ex_q = [-0.050575,0.452611,0.098865,0.884765;-0.080831,0.448197,0.158009,0.876138;-0.048101,0.452880,0.094028,0.885293;-0.021791,0.445826,0.043687,0.893786];
    sc(3).en   = [0.101107,0.311964,0.744788;0.089129,0.310571,0.743529;0.076578,0.307540,0.743770;0.063060,0.302662,0.744690];
    sc(3).ex   = [0.100544,0.322333,0.743830;0.087473,0.320516,0.744360;0.073854,0.317556,0.744510;0.061025,0.312308,0.744329];
    sc(3).en_q = [0.299893,0.330605,-0.601221,0.662794;0.286281,0.354200,-0.559624,0.692391;0.259829,0.374036,-0.507915,0.731168;0.284341,0.355759,-0.555831,0.695439];
    sc(3).ex_q = [-0.349009,-0.353462,-0.608740,0.618620;-0.292009,-0.349492,-0.570821,0.683189;-0.254531,-0.377661,-0.497559,0.738254;-0.289105,-0.351898,-0.565145,0.687892];
    sc(4).en   = [0.016359,0.242116,0.743210;0.020802,0.252170,0.743529;0.021829,0.263208,0.743019;0.020494,0.274311,0.742690];
    sc(4).ex   = [0.027382,0.235158,0.744430;0.033549,0.246231,0.744160;0.034950,0.262228,0.743170;0.032506,0.276341,0.743190];
    sc(4).en_q = [-0.435165,0.134335,0.850662,0.262599;-0.454139,0.034238,0.887753,0.066928;0.455301,0.010759,-0.890024,0.021031;0.454421,0.030266,-0.888304,0.059165];
    sc(4).ex_q = [0.433963,-0.138168,0.848313,0.270091;0.445961,-0.092377,0.871766,0.180579;-0.455300,-0.010802,-0.890022,0.021116;-0.447033,-0.087038,-0.873862,0.170143];
    sc(5).en   = [0.092931,0.333463,0.743830;0.083814,0.323921,0.744360;0.074977,0.313143,0.744510;0.068182,0.301063,0.744329];
    sc(5).ex   = [0.099811,0.325686,0.744788;0.091288,0.317155,0.743529;0.083334,0.306984,0.743770;0.075768,0.294766,0.744690];
    sc(5).en_q = [-0.213386,-0.448563,-0.371494,0.784377;-0.160861,-0.426073,-0.314453,0.832889;-0.116205,-0.440353,-0.227159,0.860804;-0.157328,-0.427390,-0.307546,0.835464];
    sc(5).ex_q = [0.174516,0.410828,-0.349869,0.823623;0.153904,0.428635,-0.300852,0.837897;0.122400,0.438671,-0.239269,0.857516;0.151559,0.429470,-0.296269,0.839529];
    sc(6).en   = [0.033306,0.241285,0.743210;0.026192,0.249664,0.743529;0.016703,0.255397,0.743019;0.006128,0.259032,0.742690];
    sc(6).ex   = [0.044371,0.248176,0.744430;0.037090,0.258551,0.744160;0.023301,0.266781,0.743170;0.009534,0.270729,0.743190];
    sc(6).en_q = [0.440049,0.117350,-0.860210,0.229397;0.402952,0.212236,-0.787692,0.414880;0.380033,0.250976,-0.742890,0.490610;0.368925,0.267036,-0.721177,0.522004];
    sc(6).ex_q = [-0.441067,-0.113465,-0.862200,0.221801;-0.426907,-0.158633,-0.834520,0.310098;-0.380009,-0.251012,-0.742844,0.490680;-0.332508,-0.311211,-0.649989,0.608357];
end