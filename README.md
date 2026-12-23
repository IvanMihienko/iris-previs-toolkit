# Iris Previs Toolkit

**Block a shot. Steer the camera. Compare a move.**

Iris Previs Toolkit is a Blender add-on for fast, editable camera previs. It creates a separate portrait stage with a simple mannequin, depth markers and a free camera. You can frame by hand, save two camera poses, and build a camera move from them as ordinary Blender keyframes.

[Install guide](#quick-start) · [Camera moves](#camera-move-previews) · [Controls](#camera-controls) · [Download v0.2.0](https://github.com/IvanMihienko/iris-previs-toolkit/releases/tag/v0.2.0)

![Motion overview: twenty-two camera moves rendered from the same Blender previs scene](docs/assets/motion-previews/motion-overview.png)

*The previews below are short looping renders from Blender 5.3.1. Each shows nine samples across a one-second move. They are examples of the motion presets, not a finished shot or a render-quality benchmark.*

## What it does

- Creates a new **9:16 previs scene** without clearing your current scene.
- Gives you a free camera you can steer in camera view using Blender’s **Camera to View** control.
- Saves and restores camera poses **A** and **B**, including position, rotation, lens and focus.
- Builds editable, Blender-native camera animation across a chosen frame range.
- Includes twenty-two deterministic camera-move presets and three easing choices.
- Keeps rendering an explicit, separate action. Creating the stage does not render anything.

## Camera move previews

| Move | Preview | What changes |
|---|---|---|
| **Dolly In** | ![Dolly In](docs/assets/motion-previews/in.gif) | Camera travels forward along its optical axis; the lens stays fixed. |
| **Optical Zoom** | ![Optical Zoom](docs/assets/motion-previews/zoom.gif) | Camera position stays fixed while focal length changes. |
| **Dolly Out** | ![Dolly Out](docs/assets/motion-previews/out.gif) | Camera travels backward along its optical axis. |
| **Orbit** | ![Orbit](docs/assets/motion-previews/orbit.gif) | Camera arcs around the subject while keeping the subject framed. |
| **Truck** | ![Truck](docs/assets/motion-previews/truck.gif) | Camera slides sideways without panning. |
| **Crane** | ![Crane](docs/assets/motion-previews/crane.gif) | Camera rises or descends while keeping the subject in view. |
| **Tracking** | ![Tracking](docs/assets/motion-previews/track.gif) | Camera follows the evaluated world motion of the chosen subject. |
| **Handheld** | ![Handheld](docs/assets/motion-previews/hand.gif) | Repeatable, low-amplitude camera sway. |
| **FPV** | ![FPV](docs/assets/motion-previews/fpv.gif) | Forward travel with an S-curve, vertical drift and a controlled bank. |
| **Dolly Zoom** | ![Dolly Zoom](docs/assets/motion-previews/vertigo.gif) | Camera travels while focal length changes to hold subject scale and shift perspective. |
| **Rack Focus** | ![Rack Focus](docs/assets/motion-previews/rack.gif) | Focus moves from a foreground mark to the subject. |
| **Diagonal Out** | ![Diagonal Out](docs/assets/motion-previews/diagonal.gif) | Camera retreats and slides sideways while keeping the subject framed. |
| **Spiral Push** | ![Spiral Push](docs/assets/motion-previews/spiral.gif) | Pushes in while orbiting and rising around the subject. |
| **Orbit Rise** | ![Orbit Rise](docs/assets/motion-previews/orbit_rise.gif) | Combines a circular orbit with a vertical climb. |
| **Arc and Tilt** | ![Arc and Tilt](docs/assets/motion-previews/arc_tilt.gif) | Arcs around the subject while rolling the horizon. |
| **Pass By** | ![Pass By](docs/assets/motion-previews/pass_by.gif) | Crosses laterally and reveals the space beyond the subject. |
| **Zigzag** | ![Zigzag](docs/assets/motion-previews/zigzag.gif) | Weaves side to side while advancing. |
| **Reveal** | ![Reveal](docs/assets/motion-previews/reveal.gif) | Starts low and occluded, then rises into the main framing. |
| **Cut to Face** | ![Cut to Face](docs/assets/motion-previews/face_cut.gif) | Makes a hard editorial cut to a close framing. |
| **Whip Pan** | ![Whip Pan](docs/assets/motion-previews/whip_pan.gif) | Whips across the frame and settles. |
| **Insert Shot** | ![Insert Shot](docs/assets/motion-previews/insert.gif) | Snaps into a tight detail framing and changes focal length. |
| **Push Orbit** | ![Push Orbit](docs/assets/motion-previews/push_orbit.gif) | Combines a forward push with a short orbit. |

The examples use the same stage and start pose to make the camera changes easier to compare. The Rack Focus preview adds a visible foreground marker so the focus transition can be seen. A still image cannot show direction or timing, so the animated previews are the useful comparison.

## Quick start

1. Download **[iris_previs-0.2.0.zip](https://github.com/IvanMihienko/iris-previs-toolkit/releases/download/v0.2.0/iris_previs-0.2.0.zip)** from the release.
2. In Blender 5.3+, open **Edit → Preferences → Get Extensions**.
3. Open the menu in the Extensions panel, choose **Install from Disk**, and select the ZIP.
4. Enable **Iris Previs Toolkit**.
5. In a 3D View, open the **N** sidebar and choose the **Iris** tab.
6. Click **Create Isolated Stage**. The add-on switches to the new scene and selects its free camera.
7. Enter camera view, enable **Camera to View**, then frame the start and end poses.
8. Click **Save A** and **Save B** to store those poses. Choose a move, easing and frame range, then click **Build Camera Move**.
9. Scrub the timeline. The camera move is regular Blender animation, ready to inspect and edit in the Dope Sheet or Graph Editor.

You can also open the [example .blend scene](examples/iris_previs_camera_take.blend) directly. It contains the stage and an editable Dolly In take.

## Camera controls

### Steer the camera by hand

1. Select **IRIS • Free camera** in the Outliner.
2. Look through it with **Numpad 0** or **View → Cameras → Active Camera**.
3. Press **N**, open **View**, and enable **Camera to View**.
4. Navigate the 3D View. Blender applies the navigation to the active camera.
5. Turn **Camera to View** off when the framing is set.

With no numpad, use Blender’s **View → Cameras → Active Camera** menu. You can enable **Emulate Numpad** and **Emulate 3 Button Mouse** in **Edit → Preferences → Input** if your keyboard or trackpad needs them.

### Save two framings

- Frame the start and click **Save A**.
- Move the camera to the end framing and click **Save B**.
- Use **Go A** and **Go B** to recall either pose.
- Set the move and frame range, then click **Build Camera Move**.

The move presets start from pose A and follow their own path controls, such as travel, side offset and angle. Pose B is a separately saved camera setup you can restore with **Go B**; the Tracking preset also uses B as its endpoint framing.

## Settings and output

- The starter stage is **720 × 1280**, **24 fps**, frames **1–72**. Change these in Output Properties to match your project.
- **Travel** and **Side / Height** use Blender scene units. The sample stage uses metres.
- **Linear**, **Soft ends** and **Through cut** set how motion progresses through the selected range.
- Choose render resolution, frame rate, file format and output path in Blender’s Output Properties.
- Click **Render This Take** only when you are ready to render. Stage setup and camera blocking do not start a render automatically.

## How it works

The add-on samples each move from a fixed starting camera pose, then writes the result as native Blender keyframes. This makes a move deterministic: changing the current timeline frame does not accumulate offsets. Camera transforms, lens, focus and shifts remain available for further editing.

The mannequin, floor grid and focus markers are simple blockout geometry. They exist to help judge framing, parallax, focus and camera travel; they are not character assets.

## Compatibility

- **Blender 5.3 or newer**
- No third-party Python packages, external assets, network requests or bundled media required
- Tested with **Blender 5.3.1** on macOS

## Development

Run the Blender smoke check from the repository root:

```bash
/Applications/Blender.app/Contents/MacOS/Blender \
  -b --factory-startup --disable-autoexec \
  --python-exit-code 1 --python tests/blender_smoke.py
```

It checks isolated scene creation, A/B capture and restore, editable camera animation, and all twenty-two motion samplers. It does not render.

To regenerate the README previews:

```bash
/Applications/Blender.app/Contents/MacOS/Blender \
  -b --factory-startup --disable-autoexec \
  --python-exit-code 1 --python examples/render_motion_previews.py
python3 examples/build_motion_gifs.py
```

The first script renders nine frames for each move. The second packages those frames into lightweight looping GIFs and rebuilds the contact sheet.

## Project status

**v0.2.0** is the first usable camera-blocking build. The current release provides a simple stage, manual camera control, A/B camera poses and the twenty-two camera-move presets above. The README previews are illustrative one-second examples from that stage.
