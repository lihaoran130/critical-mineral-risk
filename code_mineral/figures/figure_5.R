# ================================================================
# Figure 5 | Independent all-in-one R script
# Panel order: a IRN, b CHN, c CHL, d ZAR
# No source()/execution of any former plotting scripts is required.
# ================================================================

script_arg <- grep("^--file=", commandArgs(trailingOnly = FALSE), value = TRUE)
if (length(script_arg) == 1) {
  script_path <- normalizePath(sub("^--file=", "", script_arg), mustWork = TRUE)
  repository_root <- normalizePath(file.path(dirname(script_path), ".."), mustWork = TRUE)
  setwd(repository_root)
}

# install.packages(c("readxl", "dplyr", "tidyr", "tibble", "ggplot2",
#                    "ggimage", "ggnewscale", "patchwork", "cowplot", "svglite", "ragg"))

required <- c("readxl", "dplyr", "tidyr", "tibble", "ggplot2",
              "ggimage", "ggnewscale", "patchwork", "cowplot", "svglite", "ragg")
missing <- required[!vapply(required, requireNamespace, logical(1), quietly = TRUE)]
if (length(missing)) stop("Missing R packages: ", paste(missing, collapse = ", "))

library(readxl)
library(dplyr)
library(tidyr)
library(tibble)
library(ggplot2)
library(ggimage)
library(patchwork)
library(cowplot)

# ---------------------------- Paths ----------------------------
high_risk_file <- file.path("data", "processed", "情景1_高风险国家_new_算数平均分母不变.xlsx")
full_break_file <- file.path("data", "processed", "情景2_完全中断new-算术平均分母不变.xlsx")
flags_dir <- file.path("data", "raw", "circle_flags", "flags")
dir.create(file.path("outputs", "figures"), recursive = TRUE, showWarnings = FALSE)
output_stem <- file.path("outputs", "figures", "Figure5_CMSD")

stopifnot(file.exists(high_risk_file), file.exists(full_break_file), dir.exists(flags_dir))
dir.create(dirname(output_stem), recursive = TRUE, showWarnings = FALSE)

# Read each workbook only once.
data_high_risk <- read_excel(high_risk_file)
data_full_break <- read_excel(full_break_file)

# --------------------- Shared visual vocabulary -----------------
# IRN industry mapping and legend are used for the complete figure.
solar_hs <- c("8112", "280490", "261610", "280450", "2609", "8107", "2604",
              "250510", "2608", "2606", "2603", "2601", "2607")
wind_hs  <- c("2610", "2605", "2613", "2846", "2602", "2608", "2606",
              "2603", "2601", "2607")
evs_hs   <- c("2504", "283691", "2614", "2846", "2602", "2604", "250510",
              "2606", "2603", "2601", "2607")

industry_hs <- list(solar = solar_hs, wind = wind_hs, evs = evs_hs)
industry_levels <- c("solar", "wind", "evs")
industry_colors <- c(solar = "darkorange", wind = "seagreen", evs = "steelblue")
industry_labels <- c(solar = "Solar ER", wind = "Wind ER", evs = "EVs ER")

industry_lookup_irn <- enframe(industry_hs, name = "industry", value = "mineral") |>
  unnest_longer(mineral) |>
  mutate(mineral = as.character(mineral),
         industry = factor(industry, levels = industry_levels))

continent_colors <- c(
  "Asia" = "#FFE6E6", "Europe" = "#E6F3FF",
  "North America" = "#FFF2E6", "South America" = "#E6FFE6",
  "Oceania" = "#F0E6FF", "Africa" = "#FFFFE6"
)

continent_members <- list(
  Asia = c("CHN","JPN","IND","KOR","IDN","THA","VNM","TWN","SGP","MYS","PHL",
           "IRN","ARE","SAU","QAT","KAZ","GEO","UZB","AZE","ARM","PAK","LAO",
           "LKA","ISR","JOR","LBN","SYR","IRQ","AFG","BGD","NPL","BTN","MMR",
           "KHM","MNG","PRK","KGZ","TJK","TKM","MDV","BRN","TUR"),
  Europe = c("DEU","ITA","FRA","GBR","ESP","NLD","AUT","CHE","SWE","DNK","NOR",
             "FIN","RUS","UKR","HUN","CZE","PRT","GRC","ROU","ROM","BGR","HRV",
             "SVN","SVK","LTU","LVA","EST","IRL","LUX","MLT","CYP","POL","BEL",
             "MDA","MNT","SER"),
  `North America` = c("USA","CAN","MEX","CRI","PAN","GTM","NIC","HND","SLV","BLZ",
                      "JAM","CUB","DOM","HTI","TTO","BHS","BRB","LCA","GRD","VCT",
                      "ATG","KNA","DMA"),
  `South America` = c("BRA","CHL","PER","COL","VEN","ECU","BOL","PRY","URY","ARG"),
  Oceania = c("AUS"),
  Africa = c("EGY","ZAF","ZAR","ETH","KEN","TZA","UGA","RWA","GHA","NGA","MAR",
             "DZA","TUN","LBY","SDN","AGO","MOZ","ZWE","BWA","NAM","ZMB","COD","COG")
)
continent_mapping <- unlist(lapply(names(continent_members), function(z)
  setNames(rep(z, length(continent_members[[z]])), continent_members[[z]])))

# SVG filenames mostly follow lower-case ISO alpha-2 codes.
iso3_to_flag <- c(
  CHN="cn",USA="us",JPN="jp",DEU="de",IND="in",KOR="kr",ITA="it",FRA="fr",
  GBR="gb",ESP="es",CAN="ca",BRA="br",AUS="au",NLD="nl",MEX="mx",TUR="tr",
  IDN="id",THA="th",POL="pl",BEL="be",VNM="vn",TWN="tw",AUT="at",CHL="cl",
  CHE="ch",SWE="se",DNK="dk",NOR="no",FIN="fi",SGP="sg",MYS="my",PHL="ph",
  IRN="ir",ARE="ae",SAU="sa",EGY="eg",ZAF="za",ZAR="za",RUS="ru",UKR="ua",
  HUN="hu",CZE="cz",PRT="pt",GRC="gr",ROU="ro",ROM="ro",BGR="bg",HRV="hr",
  SVN="si",SVK="sk",LTU="lt",LVA="lv",EST="ee",IRL="ie",LUX="lu",MLT="mt",
  CYP="cy",QAT="qa",KAZ="kz",GEO="ge",UZB="uz",AZE="az",ARM="am",PAK="pk",
  LAO="la",LKA="lk",ISR="il",JOR="jo",LBN="lb",SYR="sy",IRQ="iq",AFG="af",
  BGD="bd",NPL="np",BTN="bt",MMR="mm",KHM="kh",MNG="mn",PRK="kp",KGZ="kg",
  TJK="tj",TKM="tm",MDV="mv",BRN="bn",ETH="et",KEN="ke",TZA="tz",UGA="ug",
  RWA="rw",GHA="gh",NGA="ng",MAR="ma",DZA="dz",TUN="tn",LBY="ly",SDN="sd",
  AGO="ao",MOZ="mz",ZWE="zw",BWA="bw",NAM="na",ZMB="zm",COD="cd",COG="cg",
  PER="pe",COL="co",VEN="ve",ECU="ec",BOL="bo",PRY="py",URY="uy",ARG="ar",
  CRI="cr",PAN="pa",GTM="gt",NIC="ni",HND="hn",SLV="sv",BLZ="bz",JAM="jm",
  CUB="cu",DOM="do",HTI="ht",TTO="tt",BHS="bs",BRB="bb",LCA="lc",GRD="gd",
  VCT="vc",ATG="ag",KNA="kn",DMA="dm",MDA="md",MNT="me",SER="rs"
)

# ----------------------- Panel specifications -------------------
specs <- list(
  IRN = list(
    source = "high", exporter = "IRN", percent = NULL, mineral = NULL,
    lookup = industry_lookup_irn, threshold = 1e-15, exclude = character(), cap = FALSE,
    top_n = 15,
    center_prefix = "IRN", center_industries = c("solar", "wind", "evs"),
    title = "Iran mineral supply disruption impact on global industries",
    subtitle = "Countries ranked by total industry impact | Stacked industry composition",
    caption = "Shared minerals are counted separately in every industry to which they belong"
  ),
  CHN = list(
    source = "full", exporter = "CHN", percent = 1, mineral = "2846",
    # HS 2846 contributes equally to both wind and EV industries in panel b.
    lookup = tibble(
      industry = factor(c("wind", "evs"), levels = industry_levels),
      mineral = c("2846", "2846")
    ),
    threshold = 1e-5, exclude = c("CIV","NGA","NIC"), cap = FALSE,
    top_n = 25,
    center_prefix = "CHN �� RE", center_industries = c("wind", "evs"),
    title = "Impact of China's Rare Earth Supply Disruption on Wind and EV Industries (50% Scenario)",
    subtitle = "Countries ranked by total industry impact | Wind and EV industry composition",
    caption = "HS 2846 is counted separately in both wind and EV industries"
  ),
  CHL = list(
    source = "full", exporter = "CHL", percent = 1, mineral = "283691",
    lookup = tibble(industry = factor("evs", levels = industry_levels), mineral = "283691"),
    threshold = 1e-5, exclude = c("CIV","NGA","NIC"), cap = FALSE,
    top_n = 25,
    center_prefix = "CHL �� Li", center_industries = "evs",
    title = "Impact of Chile's Lithium Supply Disruption on the EV Industry (100% Scenario)",
    subtitle = "Countries ranked by EV industry impact",
    caption = "HS 283691 is assigned to the EV industry"
  ),
  ZAR = list(
    source = "full", exporter = "ZAR", percent = 1, mineral = "2605",
    lookup = tibble(industry = factor("wind", levels = industry_levels), mineral = "2605"),
    threshold = 1e-5, exclude = c("CIV","NGA","NIC"), cap = TRUE,
    top_n = 25,
    center_prefix = "ZAF �� Co", center_industries = "wind",
    title = "Impact of South Africa's Mineral 2605 Supply Disruption on the Wind Industry (100% Scenario)",
    subtitle = "Countries ranked by wind industry impact",
    caption = "HS 2605 is assigned to the wind industry | Values are capped at 100%"
  )
)

# -------------------------- Helpers -----------------------------
make_sector <- function(id, n, r0, r1, width_fraction = 1, points = 20) {
  centre <- 180 - 180 * (id - 0.5) / n
  half_width <- (180 / n * width_fraction) / 2
  angles <- seq(centre - half_width, centre + half_width, length.out = points) * pi / 180
  tibble(x = c(r0 * cos(angles), r1 * cos(rev(angles))),
         y = c(r0 * sin(angles), r1 * sin(rev(angles))))
}

# Sum mineral_impact across all minerals belonging to each requested industry.
# Shared minerals are counted once within each industry to which they belong.
calculate_industry_er <- function(scenario_data, industry_hs, industries) {
  scenario_data |>
    mutate(
      mineral = as.character(mineral),
      mineral_impact = suppressWarnings(as.numeric(mineral_impact))
    ) |>
    inner_join(
      enframe(industry_hs, name = "industry", value = "mineral") |>
        unnest_longer(mineral) |>
        mutate(mineral = as.character(mineral)),
      by = "mineral"
    ) |>
    filter(industry %in% industries) |>
    group_by(industry) |>
    summarise(er = sum(mineral_impact, na.rm = TRUE), .groups = "drop") |>
    right_join(tibble(industry = industries), by = "industry") |>
    mutate(
      er = replace_na(er, 0),
      industry = factor(industry, levels = industry_levels)
    ) |>
    arrange(industry)
}

make_center_labels <- function(prefix, industry_er) {
  n_er <- nrow(industry_er)
  y_values <- switch(
    as.character(n_er),
    `3` = c(0.43, 0.26, 0.09),
    `2` = c(0.32, 0.12),
    `1` = 0.18,
    numeric()
  )

  list(
    header = tibble(x = 0, y = if (n_er == 3) 0.62 else if (n_er == 2) 0.54 else 0.48,
                    label = prefix),
    values = industry_er |>
      mutate(
        x = 0,
        y = y_values,
        label = paste0(unname(industry_labels[as.character(industry)]), " ",
                       sprintf("%.2f%%", er * 100)),
        colour = unname(industry_colors[as.character(industry)])
      )
  )
}

prepare_panel_data <- function(spec) {
  raw <- if (spec$source == "high") data_high_risk else data_full_break
  raw <- raw |> mutate(mineral = as.character(mineral)) |>
    filter(country == spec$exporter)
  if (!is.null(spec$percent)) raw <- raw |> filter(percent == spec$percent)
  if (!is.null(spec$mineral)) raw <- raw |> filter(mineral == spec$mineral)
  if (!nrow(raw)) stop("No data after filtering for ", spec$exporter)
  if (ncol(raw) < 8) stop("Expected destination-country columns from column 8 onward.")

  destination_cols <- names(raw)[8:ncol(raw)]
  industry_data <- raw |>
    select(mineral, all_of(destination_cols)) |>
    mutate(across(-mineral, ~ suppressWarnings(as.numeric(.x)))) |>
    mutate(across(-mineral, ~ replace_na(.x, 0))) |>
    inner_join(spec$lookup, by = "mineral") |>
    select(industry, all_of(destination_cols)) |>
    group_by(industry) |>
    summarise(across(everything(), ~ sum(.x, na.rm = TRUE)), .groups = "drop") |>
    pivot_longer(-industry, names_to = "country", values_to = "impact") |>
    filter(impact > spec$threshold) |>
    mutate(impact = if (spec$cap) pmin(impact, 1) else impact)

  totals <- industry_data |>
    filter(!country %in% spec$exclude) |>
    group_by(country) |>
    summarise(total_impact = sum(impact), .groups = "drop") |>
    arrange(desc(total_impact)) |>
    slice_head(n = spec$top_n) |>
    mutate(id = row_number())
  if (!nrow(totals)) stop("No positive destination impacts for ", spec$exporter)

  stacked <- totals |>
    left_join(industry_data, by = "country") |>
    mutate(industry = factor(industry, levels = industry_levels)) |>
    arrange(id, industry) |>
    group_by(country) |>
    mutate(cumulative = cumsum(impact), start_impact = lag(cumulative, default = 0)) |>
    ungroup()

  industry_er <- calculate_industry_er(raw, industry_hs, spec$center_industries)
  center_labels <- make_center_labels(spec$center_prefix, industry_er)

  list(stacked = stacked, totals = totals, center_labels = center_labels)
}

make_radial_panel <- function(spec, show_legend = FALSE) {
  dat <- prepare_panel_data(spec)
  inner <- 0.80; outer <- 2.30; flag_r <- 3.00
  n <- nrow(dat$totals)
  max_value <- max(dat$totals$total_impact, na.rm = TRUE) * 1.10

  bars <- dat$stacked |>
    mutate(r0 = inner + start_impact / max_value * (outer - inner),
           r1 = inner + cumulative / max_value * (outer - inner)) |>
    group_by(country, industry, id, impact, r0, r1) |>
    group_modify(~ make_sector(.y$id, n, .y$r0, .y$r1, 0.30, 2)) |>
    ungroup()

  backgrounds <- dat$totals |>
    mutate(continent = unname(continent_mapping[country]),
           continent = replace_na(continent, "Other"),
           bg = unname(continent_colors[continent]), bg = replace_na(bg, "#F5F5F5")) |>
    group_by(country, id, continent, bg) |>
    group_modify(~ make_sector(.y$id, n, inner, outer + 0.15, 1, 24)) |>
    ungroup()

  # Value-label placement differs by panel.
  if (spec$exporter == "IRN") {
    # Panel a: label each industry segment separately, following ͼ5IRN.R.
    industry_offset <- c(solar = 0.14, wind = 0.31, evs = 0.48)
    labels <- dat$stacked |>
      mutate(
        angle = 180 - 180 * (id - 0.5) / n,
        rad = angle * pi / 180,
        segment_mid = inner +
          ((start_impact + cumulative) / 2) / max_value * (outer - inner),
        label_track = unname(industry_offset[as.character(industry)]),
        country_shift = if_else(id %% 2L == 0L, 0.025, -0.025),
        r = pmax(segment_mid, inner + label_track) + country_shift,
        x = r * cos(rad),
        y = r * sin(rad),
        label = sprintf("%.2f%%", impact * 100),
        text_angle = angle - 90
      ) |>
      filter(impact > 0)
  } else if (spec$exporter == "CHN") {
    # Panel b: keep both industry segments, but show only one value per country,
    # while using the same staggered label positions as panel c.
    chn_label_values <- dat$stacked |>
      group_by(country) |>
      summarise(
        label_impact = first(impact),
        .groups = "drop"
      )
    labels <- dat$totals |>
      left_join(chn_label_values, by = "country") |>
      mutate(
        angle = 180 - 180 * (id - 0.5) / n,
        rad = angle * pi / 180,
        bar_end = inner + total_impact / max_value * (outer - inner),
        label_track = rep(c(0L, 2L, 1L, 3L), length.out = n()),
        label_offset = 0.08 + 0.13 * label_track,
        r = bar_end + label_offset,
        x = r * cos(rad),
        y = r * sin(rad),
        label = sprintf("%.2f%%", label_impact * 100),
        text_angle = angle - 90
      )
  } else {
    labels <- dat$totals |>
      mutate(
        angle = 180 - 180 * (id - 0.5) / n,
        rad = angle * pi / 180,
        bar_end = inner + total_impact / max_value * (outer - inner),
        # Panels b-c use four radial tracks; panel d stays on one track.
        label_track = if (spec$exporter %in% c("CHN", "CHL"))
          rep(c(0L, 2L, 1L, 3L), length.out = n()) else 0L,
        label_offset = if (spec$exporter %in% c("CHN", "CHL"))
          0.08 + 0.13 * label_track else 0.09,
        r = bar_end + label_offset,
        x = r * cos(rad),
        y = r * sin(rad),
        label = sprintf("%.2f%%", total_impact * 100),
        text_angle = angle - 90
      )
  }

  country_labels <- dat$totals |>
    mutate(angle = 180 - 180 * (id - 0.5) / n,
           rad = angle * pi / 180,
           x = (outer + 0.25) * cos(rad), y = (outer + 0.25) * sin(rad),
           hjust = if_else(angle > 90, 1, 0),
           text_angle = if_else(angle > 90, angle - 180, angle))

  flags <- dat$totals |>
    mutate(code = unname(iso3_to_flag[country]),
           angle = 180 - 180 * (id - 0.5) / n, rad = angle * pi / 180,
           x = flag_r * cos(rad), y = flag_r * sin(rad),
           image = file.path(flags_dir, paste0(code, ".svg"))) |>
    filter(!is.na(code), file.exists(image))

  inner_arc <- tibble(angle = seq(0, 180, length.out = 181)) |>
    mutate(x = inner * cos(angle * pi / 180), y = inner * sin(angle * pi / 180))

  # Invisible points create the IRN continent legend without changing the panel.
  legend_df <- tibble(continent = factor(names(continent_colors), levels = names(continent_colors)),
                      x = 0, y = 0)

  center_layers <- c(
    list(
      geom_text(
        data = dat$center_labels$header,
        aes(x, y, label = label),
        inherit.aes = FALSE,
        family = "Arial", size = 3.0, fontface = "bold", colour = "black"
      )
    ),
    lapply(seq_len(nrow(dat$center_labels$values)), function(i) {
      row <- dat$center_labels$values[i, ]
      geom_text(
        data = row,
        aes(x, y, label = label),
        inherit.aes = FALSE,
        family = "Arial", size = 2.35, fontface = "bold",
        colour = row$colour
      )
    })
  )

  ggplot() +
    geom_polygon(data = backgrounds, aes(x, y, group = country, fill = bg),
                 colour = "white", linewidth = 0.18, show.legend = FALSE) +
    scale_fill_identity() +
    ggnewscale::new_scale_fill() +
    geom_polygon(data = bars, aes(x, y, group = interaction(country, industry), fill = industry),
                 colour = "white", linewidth = 0.16) +
    geom_text(data = labels, aes(x, y, label = label, angle = text_angle),
              family = "Arial",
              size = if (spec$exporter == "IRN") 1.10 else 1.18,
              fontface = "bold", colour = "black",
              lineheight = 0.85, check_overlap = FALSE) +
    ggimage::geom_image(data = flags, aes(x, y, image = image), size = 0.055, asp = 1) +
    geom_text(data = country_labels,
              aes(x, y, label = country, angle = text_angle, hjust = hjust),
              family = "Arial", size = 1.8, fontface = "bold") +
    geom_path(data = inner_arc, aes(x, y), colour = "#333333", linewidth = 0.35) +
    center_layers +
    geom_point(data = legend_df, aes(x, y, colour = continent), alpha = 0, size = 0) +
    scale_fill_manual(values = industry_colors, breaks = industry_levels,
                      labels = industry_labels, drop = FALSE, name = NULL) +
    scale_colour_manual(values = continent_colors, breaks = names(continent_colors),
                        drop = FALSE, name = NULL) +
    guides(
      fill = guide_legend(order = 1, nrow = 1,
                          override.aes = list(colour = "white", linewidth = 0.2)),
      colour = guide_legend(order = 2, nrow = 1,
                            override.aes = list(alpha = 1, size = 3.2, shape = 15))
    ) +
    coord_fixed(xlim = c(-flag_r - 0.12, flag_r + 0.12),
                ylim = c(-0.08, flag_r + 0.10),
                clip = "off", expand = FALSE) +
    theme_void(base_family = "Arial") +
    theme(
      plot.margin = margin(-1.5, 0, -1.5, 0, unit = "mm"),
      legend.position = if (show_legend) "bottom" else "none",
      legend.direction = "horizontal", legend.box = "horizontal",
      legend.title = element_blank(), legend.text = element_text(size = 5.8),
      legend.key.size = grid::unit(3.1, "mm"),
      legend.spacing.x = grid::unit(1.0, "mm"),
      legend.box.spacing = grid::unit(0, "mm"),
      plot.background = element_rect(fill = "white", colour = NA)
    )
}

# ggnewscale is used because sector backgrounds and industry bars need separate
# fill scales. Install it once if necessary.
if (!requireNamespace("ggnewscale", quietly = TRUE))
  stop("Missing R package: ggnewscale. Run install.packages('ggnewscale').")

# ---------------------- Create four panels ----------------------
# Extract exactly one shared legend from IRN before hiding all panel legends.
p_irn <- make_radial_panel(specs$IRN, show_legend = TRUE)
p_chn <- make_radial_panel(specs$CHN, show_legend = FALSE)
p_chl <- make_radial_panel(specs$CHL, show_legend = FALSE)
p_zar <- make_radial_panel(specs$ZAR, show_legend = FALSE)

shared_irn_legend <- cowplot::get_legend(
  p_irn + theme(legend.position = "bottom", legend.box = "horizontal",
                legend.title = element_blank())
)

top_row <- cowplot::plot_grid(
  p_irn + theme(legend.position = "none"), p_chn,
  ncol = 2, labels = c("a", "b"),
  label_fontfamily = "Arial", label_fontface = "bold", label_size = 9,
  label_x = 0.01, label_y = 0.96, hjust = 0, vjust = 1,
  rel_widths = c(1, 1)
)

bottom_row <- cowplot::plot_grid(
  p_chl, p_zar,
  ncol = 2, labels = c("c", "d"),
  label_fontfamily = "Arial", label_fontface = "bold", label_size = 9,
  label_x = 0.01, label_y = 0.96, hjust = 0, vjust = 1,
  rel_widths = c(1, 1)
)

panel_grid <- cowplot::plot_grid(
  top_row, bottom_row,
  ncol = 1, rel_heights = c(1, 1),
  align = "v", axis = "lr"
)

figure5 <- cowplot::plot_grid(
  panel_grid, shared_irn_legend,
  ncol = 1, rel_heights = c(1, 0.055)
)

# --------------------- NC publication export -------------------
width_mm <- 183
height_mm <- 125
w <- width_mm / 25.4
h <- height_mm / 25.4

grDevices::cairo_pdf(paste0(output_stem, ".pdf"), width = w, height = h,
                     family = "Arial", onefile = TRUE)
print(figure5)
dev.off()

svglite::svglite(paste0(output_stem, ".svg"), width = w, height = h,
                 system_fonts = list(sans = "Arial"))
print(figure5)
dev.off()

ragg::agg_tiff(paste0(output_stem, ".tiff"), width = w, height = h,
               units = "in", res = 600, compression = "lzw", background = "white")
print(figure5)
dev.off()

ragg::agg_png(paste0(output_stem, ".png"), width = w, height = h,
              units = "in", res = 600, background = "white")
print(figure5)
dev.off()

message("Done: ", output_stem, ".{pdf,svg,tiff,png}")
