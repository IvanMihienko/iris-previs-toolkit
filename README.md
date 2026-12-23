# Iris Previs Toolkit

Editable camera blocking for Blender. The add-on creates a separate, primitive-only stage so a working scene and its cameras stay untouched.

## Current build · 0.1.0

- An isolated 9:16 Blender scene with a simple jointed mannequin and near/far depth marks.
- A free camera you can steer in camera view. In Blender, press Numpad 0, enable N → View → Camera to View, then orbit, pan, or dolly the view. Your movement changes this take camera.
- Save and restore two complete camera states, including lens and focus.
- Twelve keyframed moves: dolly in, optical zoom, dolly out, orbit, truck, crane, subject tracking, handheld, FPV, dolly zoom, rack focus, and diagonal retreat.
- Blender-native keyframes. The result remains editable and plays after the add-on is disabled.
- An explicit render button. Rendering is always a separate action; no sample renders are run on stage creation.

## Included scene

The smoke check creates examples/iris_previs_camera_take.blend: an editable stage with the example camera move. It contains no rendered images or video. Open it in Blender to inspect or change the camera keys.

## Install

1. Download iris_previs-0.1.0.zip from the project’s GitHub Releases.
2. In Blender 5.3+, open Edit → Preferences → Get Extensions → menu → Install from Disk and choose the ZIP.
3. Enable Iris Previs Toolkit.
4. In any 3D View, open the N panel and select Iris. Click Create Isolated Stage.
5. Pick the free camera in the Outliner. Enter camera view with Numpad 0 and enable N → View → Camera to View.
6. Frame the start view and press Save A; frame the end view and press Save B. Pick a move and frame range, then press Build Camera Move.
7. The generated action is ordinary Blender animation. Inspect it on the timeline and edit the camera keys in the Dope Sheet / Graph Editor.

### Mac trackpad

If there is no numpad, use View → Cameras → Active Camera. The emulate-numpad and emulate-three-button-mouse settings are in Edit → Preferences → Input. Once in camera view, enable Camera to View before navigating. Turn it off to lock the framing.

## Take settings

- Travel is in Blender units; the example stage uses metres.
- The preview stage opens at 720 × 1280, 24 fps, 72 frames. These are starter settings, not a locked deliverable.
- Change output size, frame rate, frame range, format and output path in the ordinary Blender Output Properties.
- Save camera takes A/B before building an action. The tool refuses to replace an existing camera action; duplicate the camera to make another take.
- Optical zoom changes focal length without moving the camera. Dolly moves the camera through space. Dolly Zoom combines both.
- Tracking uses the evaluated world position of the chosen subject.
- Rack Focus needs both a foreground focus mark and a subject in front of it.
- No character assets, footage, sound, fonts, network requests or third-party Python packages are included.

## Development check

Run python tests/blender_smoke.py with Blender 5.3+ as Python. The smoke script creates the scene, checks source-scene isolation, captures/restores A/B, creates an editable camera action and saves a .blend file. It intentionally does not render.

Package validation/build (Blender 5.3+):

    blender --command extension validate iris_previs
    blender --command extension build --source-dir iris_previs --output-dir dist

See PLAN.md and docs/SHOTS.md for the proposed next features and the shot-list draft. Those later features and sample renders are not claimed as implemented.