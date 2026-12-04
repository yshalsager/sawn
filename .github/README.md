<div align="center">

<img src="../site/icon.svg" width="112" height="112" alt="Sawn icon">

# صَوْن · Sawn

### صُن سمعك وبصرك

*Guard your hearing and your sight.*

Removes music from YouTube, SoundCloud, podcasts, live radio and TV, and your own files on the
phone, keeping the voices, and covers people if you choose. It also offers «قرآن ودروس», a
catalog of Quran recitations and Islamic lessons. A fork of [WizeStream](https://github.com/wizdom13/WizeStream) (itself built on
[NewPipe](https://github.com/TeamNewPipe/NewPipe)), made for Muslims, Arabic first.

[![Latest release](https://img.shields.io/github/v/release/yshalsager/sawn?style=flat-square&label=release&color=0a5340)](https://github.com/yshalsager/sawn/releases/latest)
[![Website](https://img.shields.io/badge/website-yshalsager.github.io%2Fsawn-0a5340?style=flat-square)](https://yshalsager.github.io/sawn/)
[![License: GPL-3.0](https://img.shields.io/badge/license-GPL--3.0-0a5340?style=flat-square)](../LICENSE)

**[Website](https://yshalsager.github.io/sawn/) · [Download](#download) · [How it works](#how-it-works) · [العربية](#بالعربية) · [Credits](#credits)**

</div>

> [!NOTE]
> This is an independent fork. It is not made or endorsed by WizeStream's or NewPipe's developers,
> and they are not responsible for it. Everything except the features below is their work: see
> [WizeStream's README](../README.md).

## What it adds to WizeStream

- **Remove music, on by default.** The phone separates each video's sound into voices and music
  with a small AI model and plays only the voices. It works on everything Sawn's own player plays:
  every service and plugin, podcasts, live streams, downloads and phone files. A button in the player's action
  row and a switch in Settings turn it on or off.
- **Downloads without music too.** Downloaded videos and audio are saved with only the voices, so
  they play without music in any app. Audio can also be saved without its silent parts.
- **Your phone's files too.** Files you open from the phone play without music, and
  "Save without music" makes a voices-only copy; the original stays as it is.
- **Cover people (off by default).** Pixelates people in YouTube videos, downloads and phone
  files, and in thumbnails, avatars and artwork from every service: everyone, only women or only men, as a face, a
  body box, a body outline or the whole frame, plus "Cover indecent scenes". A player button turns
  it on. See [Cover people](#cover-people) for how and its limits.
- **«قرآن ودروس».** A first-run card offers a pinned catalog of Islamic plugins (Quran
  recitations and lessons), none installed unless you pick them.
- **Hijri dates** shown next to Gregorian ones (Umm al-Qura).
- **Defaults for a Muslim audience** on a fresh install: Arabic interface and content language;
  starts on Subscriptions; no Explore feeds, no Shorts, no Up next; YouTube Restricted Mode on and
  age-restricted videos hidden; only YouTube, SoundCloud and Podcasts shown; DeArrow titles and
  thumbnails; SponsorBlock skips sponsors and self-promotion; quality up to 1080p. Everything can
  be changed in Settings, and restored backups keep their own choices.
- **Full Arabic translation** of the app.
- **Phones and Android TV.** It shows up on the TV home screen with its own banner and works
  with a remote.
- **Its own app**, with its own icon and updates from this repo. You can keep WizeStream
  installed alongside it.

### From WizeStream

Sawn keeps WizeStream's tools, several of which suit families and students of knowledge:

- **Families:** separate local profiles, and **Kids Mode** with a parent PIN protecting settings.
- **Blocking:** hide channels, videos, or title and uploader keywords from feeds and search.
- **Study:** **Learning Mode** with timestamped notes and playlist progress; searchable transcripts
  and chapters.
- **Memorising:** **A–B repeat** loops a passage you choose, such as an ayah or a page.
- **Night and car:** sleep timer, audio-only Listen mode, background playback, Android Auto.
- **Offline:** download whole playlists and queues, or a channel's new videos automatically.
- **Live radio and TV:** worldwide directories (Quran radio stations among them). They aren't
  curated: Remove music works on them, and Cover covers live channels whole.

## Download

Get `sawn_v<version>_arm64-v8a.apk` from the
**[latest release](https://github.com/yshalsager/sawn/releases/latest)**. That fits almost every
phone from the last few years. Android TVs, TV boxes and older 32-bit phones take `armeabi-v7a`
(most TVs run 32-bit Android even on 64-bit chips); `sawn_v<version>.apk`
works on both ARM kinds but is larger; `x86_64` is for emulators and x86 devices. The app checks
this repo for updates (it asks first).

Music removal needs Android 7 or newer; on first use it downloads the voice model (about 36 MB)
once. Every release is built and signed by GitHub Actions from its tag, with a
[build attestation](https://docs.github.com/en/actions/security-for-github-actions/using-artifact-attestations)
for each APK:

```
gh attestation verify sawn_v<version>_arm64-v8a.apk -R yshalsager/sawn
```

Signing certificate SHA-256: `1490631944f31de3697ef4df013971d729adfa3c888c4a5360d57e4c5b29f741`

## How it works

The separation runs **on the phone**: no audio leaves it. The player decodes the sound as usual;
Sawn feeds it in windows through the two halves of [Spleeter](https://github.com/deezer/spleeter)'s
2-stem model (voices and accompaniment) with [ONNX Runtime](https://onnxruntime.ai), keeps the
voices and plays them in sync with the picture. While the voices aren't ready, playback waits.

Limits worth knowing:

- It keeps **all** voices, singing included, so a song still has its singer.
- Percussion such as the daff is mostly removed with the rest of the music.
- It uses more battery and memory than plain playback.

### Cover people

Also **on the phone**: no picture leaves it. A second decoder reads each video ahead of playback
(a 360p copy for YouTube) and small models find faces
([YuNet](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet)), tell women
from men ([InsightFace](https://github.com/deepinsight/insightface) genderage), find bodies and
their outlines ([YOLO11n-seg](https://github.com/ultralytics/ultralytics)) and flag indecent scenes
([nsfw_model](https://github.com/GantMan/nsfw_model)). The player draws the video with those parts
pixelated; pictures go through the same checks when they're loaded. The idea and the model choices
follow [Naqi](https://github.com/haithamassoli/NaqiHalalVideoFilter).

It takes the cautious side:

- A part of a video that isn't checked yet is covered whole: briefly after opening or seeking
  (playback holds up to about 3 seconds so it resumes already checked), and throughout live streams.
- A phone file is covered per person only while it's verified to be the same file the player is
  reading; if it changes, the whole frame is covered.
- With "Women" or "Men", a face stays covered until several readings agree, and anyone it isn't
  sure about stays covered. Telling women from men is a guess from the face; it can be wrong.
- Videos from other services (PeerTube, Vimeo, Rumble, plugins…) can't be analyzed, so their
  whole frame is always covered.
- The first time it's turned on it downloads its models (about 16 MB); until then everything
  stays covered.

While Remove music or Cover people is on, videos aren't handed to a TV, Kodi or an external
player, since neither feature would work there.

Developer notes (fork build, release process, merging upstream): **[docs/musicless/README.md](../docs/musicless/README.md)**.

## Sawn or NewTube Musicless?

Both are by the same developer. | | NewTube Musicless | Sawn |
|:--|:--|:--|
| Built on | NewTube / SmartTube | WizeStream / NewPipe |
| Sources | YouTube | YouTube, SoundCloud, podcasts, live radio and TV, plugins (incl. Quran recitations and lessons), your files |
| Account | Sign in to your YouTube account: its subscriptions, history and recommendations | No account: subscriptions and history stay on the phone; subscriptions can be imported |
| Devices | Phones | Phones and Android TV |
| Remove music, Cover people | Same engine and models | Same engine and models |

Want your YouTube account and its recommendations? NewTube Musicless. No Google account, more than
YouTube, or a TV? Sawn. They install side by side.

## بالعربية

**صَوْن** يُزيل الموسيقى من يوتيوب وساوندكلاود والبودكاست والإذاعات والقنوات التلفزيونية المباشرة
وملفات هاتفك، ويغطّي الأشخاص إن شئت، ويضمّ «قرآن ودروس»: دليلًا لتلاوات القرآن الكريم والدروس.
نسخة من تطبيق WizeStream (المبني على NewPipe)، موجّهة للمسلمين، والعربية أولًا.

- **إزالة الموسيقى مفعّلة افتراضيًا**: يفصل الهاتف صوت الفيديو إلى أصوات وموسيقى بنموذج ذكاء اصطناعي
  صغير، ويشغّل الأصوات فقط، في كل الخدمات والإضافات والبودكاست والبث المباشر وملفات هاتفك. والمعالجة كلها على هاتفك، فلا يُرسَل
  أي صوت إلى أي خادم.
- **التنزيلات وملفات الهاتف بدون موسيقى أيضًا**: يُحفَظ المحمَّل بالأصوات فقط، و«حفظ بدون موسيقى» يصنع
  نسخة بلا موسيقى من ملفات هاتفك ويبقى الأصل كما هو.
- **تغطية الأشخاص (معطّلة افتراضيًا)**: تموّه الأشخاص في الفيديوهات والصور المصغّرة: الجميع، أو النساء
  فقط، أو الرجال فقط، بتغطية الوجه أو الجسم أو حدوده أو الصورة كاملة، مع «تغطية المشاهد غير اللائقة».
  وتأخذ بالأحوط: ما لم يُفحَص بعد يبقى مغطًّى، ومن لم يتبيّن التطبيقُ أرجلٌ هو أم امرأة يُغطَّى.
  وتعمل على فيديوهات يوتيوب والتنزيلات وملفات الهاتف، أما فيديوهات الخدمات الأخرى فتُغطّى صورتها كاملة.
- **«قرآن ودروس»**: دليل إضافات إسلامية للتلاوات والدروس، تختار منه ما تشاء.
- **التاريخ الهجري** بجانب الميلادي.
- **إعدادات مناسبة من أول تشغيل**: واجهة عربية، والبدء بالاشتراكات، بلا خلاصات الاستكشاف ولا المقاطع
  القصيرة ولا اقتراحات «التالي»، مع الوضع المقيّد في يوتيوب وإخفاء المحتوى المقيّد بالعمر.
- **على الهاتف والتلفاز**: يعمل على أجهزة Android TV ويُتحكَّم فيه بجهاز التحكم عن بُعد.
- **تطبيق مستقل** يُثبَّت بجانب WizeStream ويتحدّث من هذا المستودع.

**الفرق عن NewTube Musicless**: كلاهما من المطوّر نفسه وبالمحرّك نفسه لإزالة الموسيقى وتغطية الأشخاص.
NewTube Musicless ليوتيوب فقط وعلى الهاتف فقط، مع تسجيل الدخول بحسابك. أما صَوْن فبلا حساب (مع استيراد
الاشتراكات)، ويضمّ خدمات أكثر ودليلًا لتلاوات القرآن والدروس، ويعمل على الهاتف والتلفاز.

**ومن مزايا WizeStream**: ملفات شخصية لكل فرد و«وضع الأطفال» برمز سرّي، وحجب القنوات والكلمات،
و«وضع التعلّم» بملاحظات مربوطة بمواضعها في الدرس، و«تكرار النطاق A–B» للحفظ والمراجعة، ومؤقّت النوم
والاستماع دون فيديو ودعم Android Auto، وتنزيل قوائم الدروس كاملة للاستماع دون اتصال.

**التنزيل**: ملف `arm64-v8a` من [آخر إصدار](https://github.com/yshalsager/sawn/releases/latest)،
وتفاصيل أكثر في [موقع صَوْن](https://yshalsager.github.io/sawn/).

## Credits

| Project | By | Used for |
|:--|:--|:--|
| [WizeStream](https://github.com/wizdom13/WizeStream) | Wissam Shehadeh (Wisso) and contributors | The app this fork is built on |
| [NewPipe](https://github.com/TeamNewPipe/NewPipe) | Team NewPipe and contributors | The app and extractor under WizeStream |
| [NewTube Musicless](https://github.com/yshalsager/newtube-musicless) | [@yshalsager](https://github.com/yshalsager) | Where music removal and Cover people were first built |
| [Musicless](https://github.com/ieasybooks/musicless) | [الكتب المُيسّرة (ieasybooks)](https://github.com/ieasybooks) (MIT) | The idea and the separation method |
| [Spleeter](https://github.com/deezer/spleeter) | Deezer (MIT) | The 2-stem separation model |
| [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) | k2-fsa | The ONNX export of the Spleeter model |
| [ONNX Runtime](https://github.com/microsoft/onnxruntime) | Microsoft (MIT) | Running the models on the phone |
| [Naqi](https://github.com/haithamassoli/NaqiHalalVideoFilter) | [@haithamassoli](https://github.com/haithamassoli) | The idea for Cover people, its model choices and the indecent-scene rule |
| [YuNet](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet) | OpenCV Zoo (MIT) | Finding faces |
| [InsightFace](https://github.com/deepinsight/insightface) genderage | InsightFace (non-commercial research use) | Telling women from men |
| [YOLO11n-seg](https://github.com/ultralytics/ultralytics) | Ultralytics (AGPL-3.0) | Finding bodies and their outlines |
| [nsfw_model](https://github.com/GantMan/nsfw_model) | Gant Laborde (MIT) | Flagging indecent scenes |
| [SponsorBlock](https://sponsor.ajay.app) · [DeArrow](https://dearrow.ajay.app) | Ajay Ramachandran and contributors | Segment, title and thumbnail data (CC BY-NC-SA 4.0) |

Licenses for the music removal and Cover people parts ship inside the app
(`app/src/main/assets/musicless/`, `app/src/main/assets/modesty/`).

## License

[GPL-3.0](../LICENSE), the same as WizeStream and NewPipe. The Cover people models, downloaded
when it's turned on, keep their own licenses (see Credits): YOLO11n-seg is AGPL-3.0, and
InsightFace's genderage model is for non-commercial use.

---

*Sawn is an independent, unofficial project. It is not affiliated with, funded, authorized or
endorsed by Google LLC, YouTube, WizeStream's or NewPipe's developers, Deezer, Microsoft or
ieasybooks, and it hosts no content. YouTube, Android and Google are trademarks of Google LLC.*
