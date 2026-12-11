import { $, setIcon } from "@/core/dom";
import { scanState } from "@/core/scan-state";
import { categories } from "@/data/categories.data";
import { handleClassification, requestCamera } from "@/pages/shared/scan-flow";
import { haptic } from "@/services/preference.service";
import { icon } from "@/ui/icons";

/**
 * Layar "AI kurang yakin" / gagal memindai.
 * Pesan diambil dari state kegagalan terakhir.
 */
const failPage = {
  id: "fail",
  title: "Hasil",
  render() {
    return `
      <section class="screen flow center fail-screen on" data-screen="fail" aria-label="AI kurang yakin">
        <header class="bar bar-absolute">
          <button class="back" data-go="home" aria-label="Kembali ke beranda">${icon("chevron-left")}</button>
          <span class="bar-spacer"></span>
        </header>

        <span class="fail-emblem" id="fail-icon">${icon("recycle")}</span>
        <h2 id="fail-title">AI kurang yakin</h2>
        <p class="fail-msg" id="fail-msg">Coba foto yang lebih jelas ya!</p>

        <div class="fail-tips" id="fail-tips">
          <p><span>1</span>Pastikan objek terlihat utuh dan fokus.</p>
          <p><span>2</span>Cari cahaya yang lebih terang.</p>
          <p><span>3</span>Gunakan latar yang tidak terlalu ramai.</p>
        </div>

        <div class="fail-suggest" id="fail-suggest" hidden>
          <p class="fail-suggest-title">Mungkin termasuk:</p>
          <div class="fail-suggest-list" id="fail-suggest-list"></div>
        </div>

        <div class="foot foot-wide">
          <button class="btn btn-primary btn-lg" id="fail-retry">
            ${icon("camera")}Coba Lagi
          </button>
          <button class="btn btn-soft" data-pick="gal">${icon("image")}Pilih dari Galeri</button>
        </div>
      </section>`;
  },
  mount(ctx) {
    const root = ctx.root;
    const failure = scanState.failure || {
      title: "AI kurang yakin",
      message: "Coba foto yang lebih jelas ya!",
      error: false,
      notWaste: false,
    };

    $("#fail-title", root).textContent = failure.title;
    $("#fail-msg", root).textContent = failure.message;

    const tips = $("#fail-tips", root);
    if (failure.error) {
      tips.hidden = true;
    } else if (failure.notWaste) {
      tips.hidden = false;
      tips.innerHTML = `
        <p><span>1</span>Arahkan kamera ke sampah yang ingin dipilah.</p>
        <p><span>2</span>Orang, hewan, dan benda utuh bukan sampah.</p>
        <p><span>3</span>Pastikan objek sampah memenuhi bingkai.</p>`;
    } else {
      tips.hidden = false;
    }

    const emblem = $("#fail-icon", root);
    emblem.classList.toggle("error", Boolean(failure.error));
    setIcon(emblem, failure.error ? "hazard" : failure.notWaste ? "shield" : "recycle");

    /* Saran kategori teratas supaya user bisa langsung memilih
       daripada memotret ulang. */
    const suggestions = (failure.suggestions || []).filter((item) => categories[item.label]);
    if (!failure.error && suggestions.length) {
      const wrap = $("#fail-suggest", root);
      const list = $("#fail-suggest-list", root);
      wrap.hidden = false;
      const title = $(".fail-suggest-title", root);
      if (title) {
        title.textContent = failure.notWaste
          ? "Jika ini sampah, pilih jenisnya:"
          : "Mungkin termasuk:";
      }
      list.innerHTML = suggestions
        .map((item) => {
          const category = categories[item.label];
          return `
            <button class="fail-suggest-item" type="button" data-label="${item.label}" style="--c:${category.color}">
              <span class="fail-suggest-ico">${icon(category.icon)}</span>
              <b>${category.name}</b>
            </button>`;
        })
        .join("");

      list.addEventListener("click", (event) => {
        const target = event.target.closest(".fail-suggest-item");
        if (!target) return;
        const picked = suggestions.find((item) => item.label === target.dataset.label);
        const category = categories[picked?.label];
        if (!category) return;
        haptic(10);
        handleClassification(
          {
            label: picked.label,
            confidence: picked.confidence || 0,
            tips: Array.isArray(category.how) ? category.how.join(" ") : "",
            status: "success",
          },
          { manual: true },
        );
      });
    }

    $("#fail-retry", root).addEventListener("click", () => requestCamera());
  },
};

export default failPage;

